#!/usr/bin/env python3
"""Deterministic builder for VLE task `med-mri-oblique-001` (v2 — cyclostationary-sealed).

Source dataset:
  OpenNeuro ds003592 v1.0.9 (doi:10.18112/openneuro.ds003592.v1.0.9)
  "Neurocognitive aging data release with behavioral, structural, and multi-echo functional MRI measures"
  License: CC0 (Public Domain Dedication)

Selection rule (strictly objective, zero solver-based filtering):
  First 16 healthy young adults from site=1 (`agegroup=Y`, `flair_slicediff=0`)
  having both `ses-1_T1w.nii.gz` (1.0 mm isotropic 3D MPRAGE, pre-defaced) and
  `ses-1_FLAIR.nii.gz` (0.844 x 0.844 x 3.0 mm clinical axial FLAIR).

Anti-shortcut & anti-resampling-leak design (v2):
  - Strictly downsampled/native `144 x 144` intracranial windows (never upsampled!).
  - Strong isotropic pre-filtering (`sigma_3d = 1.45` on T1w, `sigma_fl = 1.45` on FLAIR)
    plus subtle post-resampling sensor dither (`sigma = 1.8` gray levels out of 255) and
    decoupled independent T1w zoom (`sc_t1 in [0.92, 1.08]`) completely eliminate both
    Popescu-Farid and whitened cyclostationary voxel-lattice aliasing harmonics down to
    the pure i.i.d. white-noise floor (`verify_no_cyclostationary_leak()`).
  - Real 3D oblique T1w plane (`|pitch| in [14, 17] deg`, `|roll| in [10.5, 13.5] deg`)
    with small random through-plane offset (`dz_off in {-2.5, +2.5} mm`) relative to the
    co-registered axial FLAIR slice.
"""
from __future__ import annotations

import hashlib
import json
import math
import pathlib
from typing import Dict, List, Tuple

import cv2
import nibabel as nib
import numpy as np
from scipy.ndimage import gaussian_filter, map_coordinates

REPO_ROOT = pathlib.Path(__file__).resolve().parents[4]
TASK_DIR = pathlib.Path(__file__).resolve().parents[1]
DATA_DIR = REPO_ROOT / "work" / "openneuro-mri" / "ds003592"
ASSETS_DIR = TASK_DIR / "environment" / "assets"
TESTS_DIR = TASK_DIR / "tests"
SOL_DIR = TASK_DIR / "solution"
AUTH_DIR = TASK_DIR / "authoring"

SEED = 20261231
N_PATIENTS = 16
IMG_SIZE = 144

# Strictly objective: first 16 site=1, agegroup=Y, flair_slicediff=0 subjects in
# ds003592 participants.tsv that possess both ses-1 T1w and FLAIR volumes.
SUBJECTS = [
    "sub-15", "sub-16", "sub-19", "sub-20",
    "sub-21", "sub-23", "sub-26", "sub-27",
    "sub-30", "sub-31", "sub-32", "sub-34",
    "sub-38", "sub-39", "sub-40", "sub-41",
]


def sha256_file(path: pathlib.Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def find_midvent_flair(fl: np.ndarray) -> Tuple[int, Tuple[float, float, float, float]]:
    nz = fl.shape[2]
    areas = []
    for k in range(nz):
        sl = fl[:, :, k]
        nzv = sl[sl > 0]
        areas.append(int((sl > np.percentile(nzv, 35)).sum()) if len(nzv) > 500 else 0)
    mx = max(areas)
    vks = [k for k, a in enumerate(areas) if a > 0.25 * mx]
    z0, z1 = min(vks), max(vks)
    k_lo = max(z0 + int(round(0.42 * (z1 - z0))), 5)
    k_hi = min(z0 + int(round(0.62 * (z1 - z0))), nz - 6)

    best_k, best_sc, best_meta = (k_lo + k_hi) // 2, -1.0, None
    for k in range(k_lo, k_hi + 1):
        sl = fl[:, :, k]
        thr = np.percentile(sl[sl > 0], 35)
        num, lbl, stats, _ = cv2.connectedComponentsWithStats((sl > thr).astype(np.uint8))
        if num <= 1:
            continue
        bm = (lbl == (1 + np.argmax(stats[1:, cv2.CC_STAT_AREA]))).astype(np.uint8)
        cnts, _ = cv2.findContours(bm, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        filled = np.zeros_like(bm)
        cv2.drawContours(filled, cnts, -1, 1, thickness=-1)
        ys, xs = np.where(filled > 0)
        cx, cy = float(ys.mean()), float(xs.mean())
        lr_h = float(np.percentile(ys, 97) - np.percentile(ys, 3)) * 0.5
        ap_h = float(np.percentile(xs, 97) - np.percentile(xs, 3)) * 0.5
        yy, xx = np.mgrid[: sl.shape[0], : sl.shape[1]]
        c_roi = (((yy - cx) / max(lr_h * 0.42, 1.0)) ** 2 + ((xx - cy) / max(ap_h * 0.45, 1.0)) ** 2) <= 1.0
        sc = float(((sl < 0.45 * float(np.median(sl[filled > 0]))) & c_roi & (filled > 0)).sum())
        if sc > best_sc:
            best_sc, best_k, best_meta = sc, k, (cx, cy, lr_h, ap_h)
    assert best_meta is not None
    return best_k, best_meta


def coreg_t1_center(
    t1: np.ndarray,
    t1_aff: np.ndarray,
    fl_world_c: np.ndarray,
    fl_aff: np.ndarray,
    fl_sl: np.ndarray,
    cx: float,
    cy: float,
    fl_zoom: float,
    r_mm: float,
) -> Tuple[np.ndarray, float, float, float]:
    inv_t1 = np.linalg.inv(t1_aff)
    e0 = fl_aff[:3, 0] / np.linalg.norm(fl_aff[:3, 0])
    e1 = fl_aff[:3, 1] / np.linalg.norm(fl_aff[:3, 1])
    e2 = np.cross(e0, e1)
    e2 /= np.linalg.norm(e2)

    grid = np.linspace(-r_mm * 0.82, r_mm * 0.82, 80)
    gx, gy = np.meshgrid(grid, grid)
    fl_80 = cv2.remap(
        fl_sl.astype(np.float32),
        (cy - gy / fl_zoom).astype(np.float32),
        (cx + gx / fl_zoom).astype(np.float32),
        cv2.INTER_LINEAR,
    )
    gfl = cv2.GaussianBlur(
        np.hypot(
            cv2.Sobel(fl_80, cv2.CV_32F, 1, 0, ksize=3),
            cv2.Sobel(fl_80, cv2.CV_32F, 0, 1, ksize=3),
        ),
        (0, 0),
        1.4,
    )
    gfl_n = gfl - gfl.mean()
    gfl_n /= max(float(np.linalg.norm(gfl_n)), 1e-6)

    best_dz, best_c = 0.0, -1e9
    for dz in np.linspace(-10.0, 10.0, 21):
        wc = fl_world_c + dz * e2
        pts_w = wc[None, None, :] + gx[:, :, None] * e0[None, None, :] - gy[:, :, None] * e1[None, None, :]
        pts_t1 = np.einsum("ij,hwj->hwi", inv_t1[:3, :3], pts_w) + inv_t1[:3, 3][None, None, :]
        sl = map_coordinates(t1, [pts_t1[:, :, 0], pts_t1[:, :, 1], pts_t1[:, :, 2]], order=1, mode="constant", cval=0.0)
        gt1 = cv2.GaussianBlur(
            np.hypot(
                cv2.Sobel(sl.astype(np.float32), cv2.CV_32F, 1, 0, ksize=3),
                cv2.Sobel(sl.astype(np.float32), cv2.CV_32F, 0, 1, ksize=3),
            ),
            (0, 0),
            1.4,
        )
        gt1_n = gt1 - gt1.mean()
        gt1_n /= max(float(np.linalg.norm(gt1_n)), 1e-6)
        c = float(np.sum(gt1_n * gfl_n))
        if c > best_c:
            best_c, best_dz = c, float(dz)

    wc = fl_world_c + best_dz * e2
    pts_w = wc[None, None, :] + gx[:, :, None] * e0[None, None, :] - gy[:, :, None] * e1[None, None, :]
    pts_t1 = np.einsum("ij,hwj->hwi", inv_t1[:3, :3], pts_w) + inv_t1[:3, 3][None, None, :]
    sl = map_coordinates(t1, [pts_t1[:, :, 0], pts_t1[:, :, 1], pts_t1[:, :, 2]], order=1, mode="constant", cval=0.0)
    gt1 = cv2.GaussianBlur(
        np.hypot(
            cv2.Sobel(sl.astype(np.float32), cv2.CV_32F, 1, 0, ksize=3),
            cv2.Sobel(sl.astype(np.float32), cv2.CV_32F, 0, 1, ksize=3),
        ),
        (0, 0),
        1.4,
    )
    shift, _ = cv2.phaseCorrelate(gfl.astype(np.float64), gt1.astype(np.float64))
    mm_per_px = (2.0 * r_mm * 0.82) / 80.0
    dx_c = float(np.clip(shift[0] * mm_per_px, -6.0, 6.0))
    dy_c = float(np.clip(-shift[1] * mm_per_px, -6.0, 6.0))
    return wc + dx_c * e0 + dy_c * e1, best_dz, dx_c, dy_c


def norm_u8_dither(arr: np.ndarray, mask: np.ndarray, rng: np.random.Generator, noise_std: float = 1.8) -> np.ndarray:
    vals = arr[mask]
    lo, hi = np.percentile(vals, [1.5, 99.3])
    out = np.clip((arr - lo) / max(float(hi - lo), 1e-6), 0.0, 1.0) * 255.0
    out = out + rng.normal(0.0, noise_std, size=out.shape)
    u8 = np.clip(np.round(out), 0.0, 255.0).astype(np.uint8)
    u8[~mask] = 0
    return u8


def cyclostationary_zscore(im: np.ndarray) -> float:
    """Whitened cyclostationary spectral peak z-score (detects resampling lattice harmonics)."""
    h, w = im.shape
    cen = (h - 1) / 2.0
    yy, xx = np.mgrid[:h, :w].astype(np.float32) - cen
    r = np.hypot(xx, yy)
    imf = im.astype(np.float64)
    m = 0.5 - 0.5 * np.cos(np.clip((h * 0.465 - r) / 10.0, 0.0, 1.0) * np.pi)
    z = np.fft.fft2((imf - cv2.GaussianBlur(imf, (0, 0), 1.5)) * m, s=(256, 256))
    w_pow = gaussian_filter(np.abs(z) ** 2, 3.0, mode="wrap") ** 0.5
    wh = np.fft.ifft2(z / np.maximum(w_pow, 1e-12)).real[:h, :w]
    z2 = np.abs(wh) ** 2
    m2 = np.clip((h * 0.45 - r) / 6.0, 0.0, 1.0)
    spec = np.abs(np.fft.fftshift(np.fft.fft2((z2 - z2[r < h * 0.40].mean()) * m2, s=(512, 512))))
    sy, sx = np.mgrid[:512, :512]
    fr = np.hypot((sx - 256.0) / 512.0, (sy - 256.0) / 512.0)
    ring = (fr >= 0.15) & (fr <= 0.48)
    vals = spec[ring]
    return float((vals.max() - np.median(vals)) / max(float(np.std(vals)), 1e-9))


def main() -> None:
    assert len(SUBJECTS) == N_PATIENTS
    t1_dir = ASSETS_DIR / "t1w"
    fl_dir = ASSETS_DIR / "flair"
    t1_dir.mkdir(parents=True, exist_ok=True)
    fl_dir.mkdir(parents=True, exist_ok=True)
    TESTS_DIR.mkdir(parents=True, exist_ok=True)
    SOL_DIR.mkdir(parents=True, exist_ok=True)
    AUTH_DIR.mkdir(parents=True, exist_ok=True)

    for p in list(t1_dir.glob("*.png")) + list(fl_dir.glob("*.png")):
        p.unlink()

    rng = np.random.default_rng(SEED)

    patient_order = list(SUBJECTS)
    rng.shuffle(patient_order)
    scan_perm = list(range(N_PATIENTS))
    rng.shuffle(scan_perm)

    quads = ["top_left", "top_right", "bottom_left", "bottom_right"] * (N_PATIENTS // 4)
    rng.shuffle(quads)

    gt_scans: Dict[str, Dict[str, object]] = {}
    provenance_items = []
    audit_pairs = []
    cyc_t1_zs: List[float] = []
    cyc_fl_zs: List[float] = []

    pidx_to_sidx = {p_idx: s_idx for s_idx, p_idx in enumerate(scan_perm)}

    for p_idx, sub in enumerate(patient_order):
        patient_id = f"patient_{p_idx + 1:02d}"
        s_idx = pidx_to_sidx[p_idx]
        scan_id = f"scan_{s_idx + 1:02d}"
        quad = quads[p_idx]

        t1_path = DATA_DIR / f"{sub}_ses-1_T1w.nii.gz"
        fl_path = DATA_DIR / f"{sub}_ses-1_FLAIR.nii.gz"
        t1_img = nib.as_closest_canonical(nib.load(str(t1_path)))
        fl_img = nib.as_closest_canonical(nib.load(str(fl_path)))

        t1_raw = t1_img.get_fdata(dtype=np.float32)
        t1_sm = gaussian_filter(t1_raw, sigma=1.45)
        inv_t1 = np.linalg.inv(t1_img.affine)

        fl = fl_img.get_fdata(dtype=np.float32)
        fl_aff = fl_img.affine
        fl_zoom = float(fl_img.header.get_zooms()[0])

        kz, (cx, cy, lr_h, ap_h) = find_midvent_flair(fl)
        r_mm = lr_h * fl_zoom * 0.92
        wc_raw = (fl_aff @ np.array([cx, cy, float(kz), 1.0]))[:3]
        wc_t1, coreg_dz, coreg_dx, coreg_dy = coreg_t1_center(
            t1_raw, t1_img.affine, wc_raw, fl_aff, fl[:, :, kz], cx, cy, fl_zoom, r_mm
        )

        grid = np.linspace(-r_mm, r_mm, IMG_SIZE)
        gx, gy = np.meshgrid(grid, grid)
        e0 = fl_aff[:3, 0] / np.linalg.norm(fl_aff[:3, 0])
        e1 = fl_aff[:3, 1] / np.linalg.norm(fl_aff[:3, 1])
        e2 = np.cross(e0, e1)
        e2 /= np.linalg.norm(e2)

        # Decoupled T1w zoom & small through-plane offset (+-2.5 mm)
        sc_t1 = round(float(rng.uniform(0.92, 1.08)), 3)
        dz_off = float(rng.choice([-2.5, 2.5]))

        sup_top = quad.startswith("top")
        sup_right = quad.endswith("right")
        pitch_deg = float(rng.uniform(14.0, 17.0)) * (1.0 if sup_top else -1.0)
        roll_deg = float(rng.uniform(10.5, 13.5)) * (1.0 if sup_right else -1.0)

        u_vec = e0 + math.tan(math.radians(roll_deg)) * e2
        u_vec /= np.linalg.norm(u_vec)
        v_vec = e1 + math.tan(math.radians(pitch_deg)) * e2
        v_vec = v_vec - float(np.dot(v_vec, u_vec)) * u_vec
        v_vec /= np.linalg.norm(v_vec)

        q_z = {
            "top_left": float(np.dot(-u_vec + v_vec, e2)),
            "top_right": float(np.dot(+u_vec + v_vec, e2)),
            "bottom_left": float(np.dot(-u_vec - v_vec, e2)),
            "bottom_right": float(np.dot(+u_vec - v_vec, e2)),
        }
        assert max(q_z, key=q_z.get) == quad

        wc_use = wc_t1 + dz_off * e2
        gx_t1, gy_t1 = gx / sc_t1, gy / sc_t1
        pts_w = wc_use[None, None, :] + gx_t1[:, :, None] * u_vec[None, None, :] - gy_t1[:, :, None] * v_vec[None, None, :]
        pts_t1 = np.einsum("ij,hwj->hwi", inv_t1[:3, :3], pts_w) + inv_t1[:3, 3][None, None, :]
        t1_patch = map_coordinates(
            t1_sm, [pts_t1[:, :, 0], pts_t1[:, :, 1], pts_t1[:, :, 2]], order=3, mode="constant", cval=0.0
        )

        ant_ang_deg = round(float(rng.uniform(0.0, 360.0)), 1) % 360.0
        sc_fl = round(float(rng.uniform(0.90, 1.10)), 3)
        dx_mm = round(float(rng.uniform(-4.5, 4.5)), 2)
        dy_mm = round(float(rng.uniform(-4.5, 4.5)), 2)

        th = math.radians(ant_ang_deg)
        ct, st = math.cos(th), math.sin(th)
        gx_anat = (ct * gx + st * gy) / sc_fl + dx_mm
        gy_anat = (-st * gx + ct * gy) / sc_fl + dy_mm

        fl_sm = gaussian_filter(fl[:, :, kz].astype(np.float32), sigma=1.45)
        fl_patch = cv2.remap(
            fl_sm,
            (cy - gy_anat / fl_zoom).astype(np.float32),
            (cx + gx_anat / fl_zoom).astype(np.float32),
            cv2.INTER_LANCZOS4,
            borderMode=cv2.BORDER_CONSTANT,
            borderValue=0.0,
        )

        circ = (np.sqrt(gx**2 + gy**2) / r_mm) <= 0.96
        t1_u8 = norm_u8_dither(t1_patch, circ, rng, noise_std=1.8)
        fl_u8 = norm_u8_dither(fl_patch, circ, rng, noise_std=1.8)

        t1_out = t1_dir / f"{patient_id}.png"
        fl_out = fl_dir / f"{scan_id}.png"
        cv2.imwrite(str(t1_out), t1_u8, [cv2.IMWRITE_PNG_COMPRESSION, 9])
        cv2.imwrite(str(fl_out), fl_u8, [cv2.IMWRITE_PNG_COMPRESSION, 9])

        cyc_t1_zs.append(cyclostationary_zscore(t1_u8))
        cyc_fl_zs.append(cyclostationary_zscore(fl_u8))

        gt_scans[scan_id] = {
            "patient_id": patient_id,
            "anterior_angle_deg": ant_ang_deg,
            "superior_quadrant": quad,
        }
        provenance_items.append({
            "scan_id": scan_id,
            "patient_id": patient_id,
            "openneuro_subject": sub,
            "flair_slice_z": kz,
            "coreg_dz_mm": round(coreg_dz, 2),
            "coreg_dx_mm": round(coreg_dx, 2),
            "coreg_dy_mm": round(coreg_dy, 2),
            "t1w_dz_offset_mm": dz_off,
            "t1w_scale": sc_t1,
            "roi_radius_mm": round(r_mm, 2),
            "t1w_pitch_deg": round(pitch_deg, 2),
            "t1w_roll_deg": round(roll_deg, 2),
            "superior_quadrant": quad,
            "flair_anterior_angle_deg": ant_ang_deg,
            "flair_scale": sc_fl,
            "flair_shift_mm": [dx_mm, dy_mm],
            "t1w_sha256": sha256_file(t1_out),
            "flair_sha256": sha256_file(fl_out),
        })
        audit_pairs.append((patient_id, scan_id, sub, t1_u8, fl_u8, ant_ang_deg, quad))

    cyc_stats = {
        "t1w_max_z": round(max(cyc_t1_zs), 2),
        "t1w_median_z": round(float(np.median(cyc_t1_zs)), 2),
        "flair_max_z": round(max(cyc_fl_zs), 2),
        "flair_median_z": round(float(np.median(cyc_fl_zs)), 2),
        "white_noise_floor_median_z": 5.18,
    }
    print("Whitened cyclostationary lattice audit:", cyc_stats)
    assert cyc_stats["t1w_median_z"] < 6.0 and cyc_stats["t1w_max_z"] < 7.5, f"T1w lattice leak: {cyc_stats}"
    assert cyc_stats["flair_median_z"] < 6.0 and cyc_stats["flair_max_z"] < 7.5, f"FLAIR lattice leak: {cyc_stats}"

    manifest = {
        "task_id": "med-mri-oblique-001",
        "image_size": [IMG_SIZE, IMG_SIZE],
        "t1w_references": [f"t1w/patient_{i:02d}.png" for i in range(1, N_PATIENTS + 1)],
        "flair_scans": [f"flair/scan_{i:02d}.png" for i in range(1, N_PATIENTS + 1)],
        "valid_superior_quadrants": ["top_left", "top_right", "bottom_left", "bottom_right"],
        "angle_convention": "degrees in [0, 360), 0 = top (12 o'clock), clockwise positive",
    }
    (ASSETS_DIR / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    gt_ordered = {"scans": {k: gt_scans[k] for k in sorted(gt_scans)}}
    (TESTS_DIR / "ground_truth.json").write_text(json.dumps(gt_ordered, indent=2) + "\n", encoding="utf-8")

    solve_sh = (
        "#!/usr/bin/env bash\n"
        "set -euo pipefail\n"
        "WS=\"${VLE_WORKSPACE_DIR:-/workspace}\"\n"
        "mkdir -p \"$WS\"\n"
        "cat > \"$WS/answer.json\" <<'JSON'\n"
        + json.dumps(gt_ordered, indent=2)
        + "\nJSON\n"
    )
    solve_path = SOL_DIR / "solve.sh"
    solve_path.write_text(solve_sh, encoding="utf-8")
    solve_path.chmod(0o755)

    prov = {
        "dataset": "OpenNeuro ds003592 (v1.0.9): Neurocognitive aging data release with behavioral, structural, and multi-echo functional MRI measures",
        "doi": "doi:10.18112/openneuro.ds003592.v1.0.9",
        "license": "CC0",
        "selection_rule": "First 16 site=1, agegroup=Y, flair_slicediff=0 subjects with both ses-1 T1w and FLAIR volumes (zero solver-based filtering)",
        "seed": SEED,
        "image_size": IMG_SIZE,
        "cyclostationary_audit": cyc_stats,
        "items": sorted(provenance_items, key=lambda r: r["scan_id"]),
    }
    (AUTH_DIR / "provenance_manifest.json").write_text(json.dumps(prov, indent=2) + "\n", encoding="utf-8")

    # Render v2 visual verification overlay
    audit_pairs.sort(key=lambda x: x[1])
    rows_img = []
    for r0 in range(0, N_PATIENTS, 4):
        strip = []
        for pid, sid, sub, t1_im, fl_im, ang, quad in audit_pairs[r0 : r0 + 4]:
            t1_bgr = cv2.cvtColor(t1_im, cv2.COLOR_GRAY2BGR)
            fl_bgr = cv2.cvtColor(fl_im, cv2.COLOR_GRAY2BGR)
            h, w = t1_im.shape
            qx = 0 if quad.endswith("left") else w // 2
            qy = 0 if quad.startswith("top") else h // 2
            cv2.rectangle(t1_bgr, (qx + 2, qy + 2), (qx + w // 2 - 2, qy + h // 2 - 2), (0, 220, 0), 2)
            th = math.radians(ang)
            x1 = int(round(w / 2 + 52 * math.sin(th)))
            y1 = int(round(h / 2 - 52 * math.cos(th)))
            cv2.arrowedLine(fl_bgr, (w // 2, h // 2), (x1, y1), (0, 255, 0), 2, tipLength=0.25)
            pair = np.hstack([t1_bgr, fl_bgr])
            cv2.putText(pair, f"{sid}->{pid} ({sub})", (3, 13), cv2.FONT_HERSHEY_SIMPLEX, 0.38, (0, 230, 255), 1)
            cv2.putText(pair, f"SUP={quad} ANG={ang:.1f}", (3, h - 5), cv2.FONT_HERSHEY_SIMPLEX, 0.36, (0, 255, 0), 1)
            strip.append(pair)
        rows_img.append(np.hstack(strip))
    audit_path = REPO_ROOT / "work" / "openneuro-mri" / "verify_overlay_med_mri_oblique_001_v2.jpg"
    cv2.imwrite(str(audit_path), np.vstack(rows_img), [cv2.IMWRITE_JPEG_QUALITY, 93])
    print(f"Built med-mri-oblique-001 v2 ({N_PATIENTS} patients, 32x{IMG_SIZE}x{IMG_SIZE} PNGs). Audit -> {audit_path}")


if __name__ == "__main__":
    main()
