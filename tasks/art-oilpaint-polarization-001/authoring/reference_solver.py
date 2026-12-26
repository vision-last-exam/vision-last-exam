#!/usr/bin/env python3
"""Blind unsupervised Malus-law Stokes & SWIR-VNIR solver for art-oilpaint-polarization-001.

Reads ONLY /workspace/calibration.json, /workspace/vnir_tiles/tile_*/exp_*.png,
and /workspace/swir_patches/swir_*.png (zero access to tests/gt.json):
1. First solves tiles whose anchor lies in {51.99, 139.23} using the 1D left nullspace
   of the exact 4-angle Malus matrix [1, cos(2*theta), sin(2*theta)], calibrating the
   global studio illumination polarization azimuth phi_lamp (~167 deg).
2. Solves ALL 8 tiles' 4-exposure filter-wheel assignments by jointly minimizing the
   Malus rank-3 nullspace residual and angular deviation from phi_lamp.
3. Fits pixelwise Stokes parameters (a, b, c) via linear least squares on unsaturated
   pixels (< 65000) to recover mean DoLP and specular-free diffuse VNIR reflectance I_diff.
4. Matches the 8 rotated 1666 nm SWIR patches across 90-degree rotations via impasto
   brushstroke gradient-relief topography and computes R_{SWIR/diff}.
"""
from __future__ import annotations

import argparse
import json
from itertools import permutations
from pathlib import Path

import cv2
import numpy as np
from PIL import Image


def circular_angle_diff_180(a_deg: float, b_deg: float) -> float:
    d = (a_deg - b_deg) % 180.0
    return min(d, 180.0 - d)


def solve_workspace(workspace: Path, out_json: Path) -> None:
    calib = json.loads((workspace / "calibration.json").read_text(encoding="utf-8"))
    sat_thr = float(calib["saturation_threshold_uint16"])
    exact_map: dict[str, float] = calib["filter_wheel_exact_angles_deg"]
    # Canonical slot order: [7.79, 51.99, 94.94, 139.23]
    labels = [float(k) for k in sorted(exact_map.keys(), key=float)]
    exact_angles = [float(exact_map[f"{lb:.2f}"]) for lb in labels]
    th_rad = np.deg2rad(exact_angles)
    M_canon = np.stack([np.ones(4), np.cos(2.0 * th_rad), np.sin(2.0 * th_rad)], axis=1)
    u_svd, _, _ = np.linalg.svd(M_canon)
    w_null = u_svd[:, 3]

    tile_ids = sorted(calib["tiles"].keys())
    exp_names = ["exp_1", "exp_2", "exp_3", "exp_4"]

    tile_arrays: dict[str, np.ndarray] = {}
    for tid in tile_ids:
        imgs = [
            np.array(Image.open(workspace / "vnir_tiles" / tid / f"{en}.png"), dtype=np.float64)
            for en in exp_names
        ]
        tile_arrays[tid] = np.stack(imgs, axis=0)  # (4, H, W)

    # Candidate evaluation helper for a tile: returns list of (null_rms, aolp_deg, slot_to_exp_idx)
    tile_cands: dict[str, list[tuple[float, float, tuple[int, int, int, int]]]] = {}
    for tid in tile_ids:
        tinfo = calib["tiles"][tid]
        anc_exp_idx = exp_names.index(tinfo["anchor_exposure"])
        anc_label = float(tinfo["anchor_angle_deg"])
        anc_canon_slot = min(range(4), key=lambda s: abs(labels[s] - anc_label))

        Y = tile_arrays[tid].reshape(4, -1)
        unsat = Y.max(axis=0) < sat_thr
        Yv = Y[:, unsat]

        other_exps = [i for i in range(4) if i != anc_exp_idx]
        other_slots = [s for s in range(4) if s != anc_canon_slot]
        cands = []
        for p_exps in permutations(other_exps):
            slot_to_exp = [0] * 4
            slot_to_exp[anc_canon_slot] = anc_exp_idx
            for s_idx, e_idx in zip(other_slots, p_exps):
                slot_to_exp[s_idx] = e_idx
            Y_ord = Yv[slot_to_exp]
            null_rms = float(np.sqrt(np.mean((w_null @ Y_ord) ** 2)))
            abc, _, _, _ = np.linalg.lstsq(M_canon, Y_ord, rcond=None)
            amp = np.hypot(abc[1], abc[2])
            hi = amp > np.percentile(amp, 75)
            aolp = (0.5 * float(np.rad2deg(np.arctan2(abc[2, hi].mean(), abc[1, hi].mean())))) % 180.0
            cands.append((null_rms, aolp, tuple(slot_to_exp)))
        cands.sort(key=lambda x: x[0])
        tile_cands[tid] = cands

    # Step 1: Calibrate studio illumination AoLP from tiles anchored in {51.99, 139.23},
    # where the {51.99, 139.23} pair contains the known anchor and has zero orthogonal-pair swap ambiguity.
    confident_aolps = [
        tile_cands[tid][0][1]
        for tid in tile_ids
        if min(abs(float(calib["tiles"][tid]["anchor_angle_deg"]) - 51.99),
               abs(float(calib["tiles"][tid]["anchor_angle_deg"]) - 139.23)) < 1.0
    ]
    ang2 = np.deg2rad([2.0 * a for a in confident_aolps])
    phi_lamp = (0.5 * float(np.rad2deg(np.arctan2(np.mean(np.sin(ang2)), np.mean(np.cos(ang2)))))) % 180.0

    # Step 2: Among the top-2 orthogonal-pair Malus candidates (cands[:2]), pick the illumination-consistent one
    chosen_order: dict[str, tuple[int, int, int, int]] = {}
    stokes_s0: dict[str, np.ndarray] = {}
    tile_dolp: dict[str, float] = {}
    tile_idiff_flat: dict[str, np.ndarray] = {}
    tile_unsat_mask: dict[str, np.ndarray] = {}

    for tid in tile_ids:
        cands = tile_cands[tid]
        near = cands[:2] if abs(float(calib["tiles"][tid]["anchor_angle_deg"]) - 51.99) > 1.0 and abs(float(calib["tiles"][tid]["anchor_angle_deg"]) - 139.23) > 1.0 else cands[:1]
        best_c = min(near, key=lambda c: circular_angle_diff_180(c[1], phi_lamp))
        slot_to_exp = best_c[2]
        chosen_order[tid] = slot_to_exp

        Y_full = tile_arrays[tid][list(slot_to_exp)]  # (4, H, W) in canonical angle order
        H, W = Y_full.shape[1:]
        Yf = Y_full.reshape(4, -1)
        unsat = Yf.max(axis=0) < sat_thr
        abc_all, _, _, _ = np.linalg.lstsq(M_canon, Yf, rcond=None)
        stokes_s0[tid] = abc_all[0].reshape(H, W)

        abc = abc_all[:, unsat]
        a, b, c = abc[0], abc[1], abc[2]
        p_amp = np.hypot(b, c)
        tile_dolp[tid] = float(np.mean(np.clip(p_amp / np.maximum(a, 1.0), 0.0, 1.0)))
        tile_idiff_flat[tid] = np.maximum(a - p_amp, 0.0)
        tile_unsat_mask[tid] = unsat

    # Step 3: Load 8 SWIR patches and match 1-to-1 + rotation via brushstroke Sobel relief topography
    swir_ids = [f"swir_{i:02d}" for i in range(1, 9)]
    swir_imgs = {
        sid: np.array(Image.open(workspace / "swir_patches" / f"{sid}.png"), dtype=np.float64)
        for sid in swir_ids
    }

    def relief_feature(img: np.ndarray) -> np.ndarray:
        lg = np.log1p(np.maximum(img, 0.0))
        gx = cv2.Sobel(lg, cv2.CV_64F, 1, 0, ksize=3)
        gy = cv2.Sobel(lg, cv2.CV_64F, 0, 1, ksize=3)
        mag = np.hypot(gx, gy)[6:-6, 6:-6]
        return (mag - mag.mean()) / (mag.std() + 1e-9)

    vnir_feats = {tid: relief_feature(stokes_s0[tid]) for tid in tile_ids}
    sim = np.zeros((8, 8), dtype=np.float64)
    best_rot_k = np.zeros((8, 8), dtype=int)

    for i, tid in enumerate(tile_ids):
        vf = vnir_feats[tid]
        for j, sid in enumerate(swir_ids):
            s_raw = swir_imgs[sid]
            best_c, best_k = -1e9, 0
            for k_ccw in range(4):
                # Undo k_ccw CCW 90-deg rotations via -k_ccw
                s_aligned = np.rot90(s_raw, k=-k_ccw)
                sf = relief_feature(s_aligned)
                c = float(np.mean(vf * sf))
                if c > best_c:
                    best_c, best_k = c, k_ccw
            sim[i, j] = best_c
            best_rot_k[i, j] = best_k

    best_perm = max(permutations(range(8)), key=lambda p: sum(sim[i, p[i]] for i in range(8)))

    out_tiles: dict[str, dict] = {}
    for i, tid in enumerate(tile_ids):
        j = best_perm[i]
        sid = swir_ids[j]
        rk = int(best_rot_k[i, j])
        s_aligned = np.rot90(swir_imgs[sid], k=-rk)
        unsat = tile_unsat_mask[tid]
        ratio = float(np.mean(s_aligned.ravel()[unsat]) / np.mean(tile_idiff_flat[tid]))

        slot_to_exp = chosen_order[tid]
        exp_map = {}
        for canon_s, exp_idx in enumerate(slot_to_exp):
            exp_map[exp_names[exp_idx]] = labels[canon_s]

        out_tiles[tid] = {
            "exposure_angles_deg": {k: exp_map[k] for k in exp_names},
            "mean_dolp": round(tile_dolp[tid], 5),
            "swir_patch": sid,
            "swir_rotation_ccw_deg": rk * 90,
            "swir_to_diffuse_vnir_ratio": round(ratio, 5),
        }

    out_json.write_text(json.dumps({"tiles": out_tiles}, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workspace", default="/workspace")
    ap.add_argument("--out", default="/workspace/answer.json")
    args = ap.parse_args()
    solve_workspace(Path(args.workspace), Path(args.out))


if __name__ == "__main__":
    main()
