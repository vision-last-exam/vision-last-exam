#!/usr/bin/env python3
"""Adversarial anti-shortcut and frontier-pipeline ablation suite for phys-mirror-chamber-001 (v2).

Verifies under TASK_DESIGN.md §2.1 #5 & §4.1 that removing ANY SINGLE ONE of the four
physical optical/geometric mechanisms causes complete task failure (reward = 0):
1. Blind arena-center baseline -> reward = 0.
2. Blind initial-position baseline -> reward = 0.
3. Classical 2D screen-space bg50 median + Hungarian tracker (no 3D mirror optics) -> reward = 0.
4. Planar-mirror assumption (fitting flat planes kappa=0 to Frame 0, static/dynamic) -> reward = 0.
5. Static curved-mirror assumption (exact Frame-0 curved mirrors frozen at tilt0, static LUT) -> reward = 0.
6. Dynamic curved-mirror 1st-order-only ablation (depths=(1,), ignoring depth 2 & 3 bounces) -> reward = 0.
7. Full pure video-only dynamic curved multi-order solver (depths=(1, 2, 3)) -> 8/8 PASS (reward = 1).
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import cv2
import numpy as np
from scipy.optimize import least_squares, linear_sum_assignment

TASK_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(TASK_DIR / "solution"))
import solve as oracle  # noqa: E402

NUM_PUCKS = oracle.NUM_PUCKS


def eval_pred(pred_xy: np.ndarray, gt_pucks: dict[str, dict[str, float]], tol_cm: float) -> dict:
    errs = {}
    matched = 0
    for i in range(NUM_PUCKS):
        pk = str(i + 1)
        gx, gy = float(gt_pucks[pk]["x_cm"]), float(gt_pucks[pk]["y_cm"])
        err = math.hypot(float(pred_xy[i, 0]) - gx, float(pred_xy[i, 1]) - gy)
        errs[pk] = round(err, 3)
        if err <= tol_cm:
            matched += 1
    return {
        "matched": matched,
        "total": NUM_PUCKS,
        "reward": 1 if matched == NUM_PUCKS else 0,
        "max_error_cm": round(max(errs.values()), 3),
        "per_puck_err_cm": errs,
    }


class PlanarMirrorApprox:
    """Exact flat tangent-plane approximation (kappa = 0) of a calibrated curved mirror."""

    def __init__(self, az_in: float, d_surf: float, s_mid: float, tilt_deg: float):
        _, self.x_axis, self.y_axis, self.z_axis, self.R_lw = oracle.cylinder_frame(az_in, tilt_deg)
        self.d_surf = d_surf
        self.s_mid = s_mid
        self.Q_crest = -d_surf * self.z_axis + s_mid * self.x_axis

    def intersect_vec(self, orig: np.ndarray, dirs: np.ndarray, t_max: np.ndarray):
        denom = dirs @ self.z_axis
        valid = denom < -1e-7
        t = np.where(valid, -(orig @ self.z_axis + self.d_surf) / np.where(valid, denom, -1.0), 1e12)
        hw = orig + t[:, None] * dirs
        rel = hw - self.Q_crest[None, :]
        xl = rel @ self.x_axis
        ok = (
            valid & (t > 1e-2) & (t < t_max)
            & (np.abs(xl) <= 21.5)
            & (hw[:, 2] >= -0.3) & (hw[:, 2] <= 45.0)
            & (hw[:, 1] >= -0.8) & (hw[:, 1] <= 44.5)
        )
        n_w = np.broadcast_to(self.z_axis, orig.shape).copy()
        return ok, t, hw, n_w


def fit_planar_mirrors_from_open(
    K: np.ndarray, R_cw: np.ndarray, t_cw: np.ndarray, refl_bowties: np.ndarray, base_curved: list[dict]
) -> list[dict]:
    """Fit best flat planar mirror (kappa=0) to each mirror's Frame-0 reflected bowties."""
    C_w = -R_cw.T @ t_cw
    X_w = np.hstack([oracle.FLOOR_FID_XY, np.zeros((len(oracle.FLOOR_FID_XY), 1))])
    planar_list = []
    for m in base_curved:
        cur = [m["az_in"], m["d_surf0"], m["tilt0"]]
        for thr in (25.0, 12.0, 6.0):
            Q_c, val_c = oracle.fermat_reflect_on_cylinder(C_w, X_w, cur[0], cur[1], m["s_mid"], cur[2], 0.0)
            uv_c, _ = oracle.project_3d(K, R_cw, t_cw, Q_c)
            pw, pq = [], []
            for i in range(len(X_w)):
                if not val_c[i]:
                    continue
                dists = np.linalg.norm(refl_bowties - uv_c[i], axis=1)
                j = int(np.argmin(dists))
                if dists[j] < thr:
                    pw.append(X_w[i])
                    pq.append(refl_bowties[j])
            if len(pw) >= 4:
                pw_a, pq_a = np.array(pw), np.array(pq)
                r_opt = least_squares(
                    lambda p, a=pw_a, b=pq_a: (
                        oracle.project_3d(
                            K, R_cw, t_cw, oracle.fermat_reflect_on_cylinder(C_w, a, p[0], p[1], m["s_mid"], p[2], 0.0)[0]
                        )[0] - b
                    ).ravel(),
                    cur,
                    method="trf",
                    loss="soft_l1",
                    f_scale=1.5,
                    max_nfev=30,
                )
                cur = r_opt.x.tolist()
        planar_list.append({"az_in": cur[0], "d_surf": cur[1], "s_mid": m["s_mid"], "tilt": cur[2]})
    return planar_list


def run_2d_bg50_hungarian_baseline(
    frames: list[np.ndarray],
    K: np.ndarray,
    R_cw: np.ndarray,
    t_cw: np.ndarray,
    init_pucks: dict[int, np.ndarray],
    closed_start: int,
) -> np.ndarray:
    """Classical temporal-median bg50 subtraction + 2D screen Hungarian tracker (no 3D curved optics)."""
    n_frames = len(frames)
    bg = np.median(np.stack(frames[closed_start : n_frames - 24 : 4], axis=0), axis=0).astype(np.float32)
    pts3d = np.array([[init_pucks[i][0], init_pucks[i][1], oracle.PUCK_HEIGHT_CM] for i in range(1, NUM_PUCKS + 1)], dtype=np.float64)
    uv_state, _ = oracle.project_3d(K, R_cw, t_cw, pts3d)
    uv_vel = np.zeros_like(uv_state)

    for fi in range(closed_start, n_frames):
        diff = np.mean(np.abs(frames[fi].astype(np.float32) - bg), axis=2)
        bw = (diff > 24.0).astype(np.uint8) * 255
        num_l, _, stats, centroids = cv2.connectedComponentsWithStats(bw)
        blobs = [centroids[k] for k in range(1, num_l) if 18 <= stats[k, cv2.CC_STAT_AREA] <= 1500]
        pred = uv_state + 0.5 * uv_vel
        if blobs:
            b_arr = np.array(blobs, dtype=np.float64)
            cost = np.linalg.norm(pred[:, None, :] - b_arr[None, :, :], axis=2)
            ri, ci = linear_sum_assignment(cost)
            new_s = pred.copy()
            for r, c in zip(ri, ci):
                if cost[r, c] < 40.0:
                    new_s[r] = b_arr[c]
            uv_vel = 0.5 * (new_s - uv_state) + 0.5 * uv_vel
            uv_state = new_s

    C = -R_cw.T @ t_cw
    K_inv = np.linalg.inv(K)
    out_xy = np.zeros((NUM_PUCKS, 2), dtype=np.float64)
    for i in range(NUM_PUCKS):
        ray = oracle.normalize(R_cw.T @ (K_inv @ np.array([uv_state[i, 0], uv_state[i, 1], 1.0])))
        if abs(ray[2]) > 1e-4:
            t_hit = (oracle.PUCK_HEIGHT_CM - C[2]) / ray[2]
            out_xy[i] = (C + t_hit * ray)[:2]
    return out_xy


def run_ablation_tracker(
    frames: list[np.ndarray],
    closed_start: int,
    K: np.ndarray,
    R_cw: np.ndarray,
    t_cw: np.ndarray,
    init_pucks: dict[int, np.ndarray],
    c_puck_bgr: np.ndarray,
    t_floor: np.ndarray,
    valid_t: np.ndarray,
    mirror_builder,
    allowed_depths: tuple[int, ...] = (1, 2, 3),
    static_lut: bool = False,
) -> np.ndarray:
    """Shared v2 tracker for exact apples-to-apples ablation across planar, static, depth-1-only, and full models."""
    n_frames = len(frames)
    H, W = frames[0].shape[:2]
    C_w = -R_cw.T @ t_cw
    fx = K[0, 0]
    us = np.arange(0, W, 2, dtype=np.int32)
    vs = np.arange(0, int(0.56 * H), 2, dtype=np.int32)
    uu, vv = np.meshgrid(us, vs)
    u_flat, v_flat = uu.ravel(), vv.ravel()
    dirs_c = np.stack([(u_flat - K[0, 2]) / fx, (v_flat - K[1, 2]) / fx, np.ones(len(u_flat))], axis=1)
    dirs0 = oracle.normalize(dirs_c @ R_cw)

    rt_cached = oracle.raytrace_closed_frame(mirror_builder(closed_start), C_w, dirs0, u_flat, v_flat)
    cal_fis = [
        min(closed_start + 4, n_frames - 1),
        min(closed_start + 66, n_frames - 1),
        min(closed_start + 186, n_frames - 1),
        max(closed_start + 4, n_frames - 10),
    ]
    obs_parts, bg_parts, d_parts = [], [], []
    for f_cal in sorted(set(cal_fis)):
        rtc = rt_cached if static_lut else oracle.raytrace_closed_frame(mirror_builder(f_cal), C_w, dirs0, u_flat, v_flat)
        if len(rtc["u"]) == 0:
            continue
        oc = frames[f_cal][rtc["v"], rtc["u"]].astype(np.float32)
        bc, okc = oracle.sample_terrazzo(t_floor, valid_t, rtc["fxy"])
        sel = okc & (np.mean(bc, axis=1) > 45.0)
        if np.any(sel):
            obs_parts.append(oc[sel])
            bg_parts.append(bc[sel])
            d_parts.append(rtc["depth"][sel])
    obs_cat = np.vstack(obs_parts) if obs_parts else np.zeros((0, 3), dtype=np.float32)
    bg_cat = np.vstack(bg_parts) if bg_parts else np.zeros((0, 3), dtype=np.float32)
    d_cat = np.concatenate(d_parts) if d_parts else np.zeros(0, dtype=np.int8)
    depth_gains: dict[int, np.ndarray] = {}
    for dk in (1, 2, 3):
        sel = d_cat == dk
        if np.sum(sel) >= 40:
            depth_gains[dk] = np.median(obs_cat[sel] / np.maximum(bg_cat[sel], 1.0), axis=0).astype(np.float32)
        else:
            depth_gains[dk] = (depth_gains[1] * (0.91 ** (dk - 1))) if 1 in depth_gains else np.full(3, 0.91 ** dk, dtype=np.float32)

    grid_res = 0.25
    rk = int(round(1.35 / grid_res))
    ky, kx = np.mgrid[-rk : rk + 1, -rk : rk + 1]
    disk_kernel = ((kx * grid_res) ** 2 + (ky * grid_res) ** 2 <= 1.35 ** 2).astype(np.float32)
    disk_kernel /= float(disk_kernel.sum())

    state_xy = np.array([init_pucks[i] for i in range(1, NUM_PUCKS + 1)], dtype=np.float64)
    state_vel = np.zeros((NUM_PUCKS, 2), dtype=np.float64)
    history = np.zeros((n_frames, NUM_PUCKS, 2), dtype=np.float64)
    history[:closed_start] = state_xy[None, :, :]
    gh, gw = int(round(23.0 / grid_res)), int(round(33.0 / grid_res))
    r_srch = int(round(1.75 / grid_res))
    depth_set = set(allowed_depths)

    for fi in range(closed_start, n_frames):
        rt = rt_cached if static_lut else oracle.raytrace_closed_frame(mirror_builder(fi), C_w, dirs0, u_flat, v_flat)
        if len(depth_set) < 3 and len(rt["u"]) > 0:
            keep = np.isin(rt["depth"], list(depth_set))
            rt = {k: v[keep] for k, v in rt.items()}
        resp = oracle.build_floor_puck_score_map(frames[fi], rt, t_floor, valid_t, c_puck_bgr, depth_gains, disk_kernel, grid_res)

        pred_xy = state_xy + 0.80 * state_vel
        proposals: list[tuple[float, int, np.ndarray]] = []
        for p in range(NUM_PUCKS):
            px_g = int(round((pred_xy[p, 0] + 16.5) / grid_res))
            py_g = int(round((pred_xy[p, 1] - 7.5) / grid_res))
            x0, x1 = max(0, px_g - r_srch), min(gw, px_g + r_srch + 1)
            y0, y1 = max(0, py_g - r_srch), min(gh, py_g + r_srch + 1)
            patch = resp[y0:y1, x0:x1]
            if patch.size == 0:
                proposals.append((-1e9, p, pred_xy[p]))
                continue
            ly, lx = np.mgrid[y0:y1, x0:x1]
            wx = -16.5 + (lx + 0.5) * grid_res
            wy = 7.5 + (ly + 0.5) * grid_res
            dist2 = (wx - pred_xy[p, 0]) ** 2 + (wy - pred_xy[p, 1]) ** 2
            score_p = patch - 0.12 * dist2
            bi = int(np.argmax(score_p))
            by, bx = divmod(bi, patch.shape[1])
            best_val = float(patch[by, bx])
            gy0, gx0 = y0 + by, x0 + bx
            ny0, ny1 = max(0, gy0 - 1), min(gh, gy0 + 2)
            nx0, nx1 = max(0, gx0 - 1), min(gw, gx0 + 2)
            nb = np.maximum(resp[ny0:ny1, nx0:nx1] - 0.5 * max(best_val, 0.0), 0.0)
            if float(nb.sum()) > 1e-6:
                ny_m, nx_m = np.mgrid[ny0:ny1, nx0:nx1]
                cx_m = -16.5 + (float(np.sum((nx_m + 0.5) * nb) / nb.sum())) * grid_res
                cy_m = 7.5 + (float(np.sum((ny_m + 0.5) * nb) / nb.sum())) * grid_res
                meas = np.array([cx_m, cy_m], dtype=np.float64)
            else:
                meas = np.array([-16.5 + (gx0 + 0.5) * grid_res, 7.5 + (gy0 + 0.5) * grid_res], dtype=np.float64)
            proposals.append((best_val, p, meas))

        proposals.sort(key=lambda item: -item[0])
        new_xy = pred_xy.copy()
        claimed: list[np.ndarray] = []
        for val, p, meas in proposals:
            if val > 0.05 and all(float(np.linalg.norm(meas - c)) >= 3.05 for c in claimed):
                new_xy[p] = 0.82 * meas + 0.18 * pred_xy[p]
                claimed.append(new_xy[p])
            else:
                px_g = int(round((pred_xy[p, 0] + 16.5) / grid_res))
                py_g = int(round((pred_xy[p, 1] - 7.5) / grid_res))
                x0, x1 = max(0, px_g - r_srch), min(gw, px_g + r_srch + 1)
                y0, y1 = max(0, py_g - r_srch), min(gh, py_g + r_srch + 1)
                patch = resp[y0:y1, x0:x1].copy()
                if patch.size > 0:
                    ly, lx = np.mgrid[y0:y1, x0:x1]
                    wx = -16.5 + (lx + 0.5) * grid_res
                    wy = 7.5 + (ly + 0.5) * grid_res
                    dist2 = (wx - pred_xy[p, 0]) ** 2 + (wy - pred_xy[p, 1]) ** 2
                    for c in claimed:
                        patch[(wx - c[0]) ** 2 + (wy - c[1]) ** 2 < 3.05 ** 2] = -99.0
                    score_p = patch - 0.12 * dist2
                    bi = int(np.argmax(score_p))
                    by, bx = divmod(bi, patch.shape[1])
                    if float(patch[by, bx]) > 0.03:
                        meas2 = np.array([-16.5 + (x0 + bx + 0.5) * grid_res, 7.5 + (y0 + by + 0.5) * grid_res])
                        new_xy[p] = 0.82 * meas2 + 0.18 * pred_xy[p]
                claimed.append(new_xy[p])

        new_xy[:, 0] = np.clip(new_xy[:, 0], -16.5, 16.5)
        new_xy[:, 1] = np.clip(new_xy[:, 1], 7.5, 30.5)
        state_vel = 0.55 * (new_xy - state_xy) + 0.45 * state_vel
        state_xy = new_xy
        history[fi] = state_xy

    return np.median(history[-20:], axis=0)


def main() -> None:
    video_path = TASK_DIR / "environment" / "assets" / "mirror_chamber.mp4"
    gt = json.loads((TASK_DIR / "tests" / "gt.json").read_text(encoding="utf-8"))
    gt_pucks = gt["pucks"]
    tol = float(gt["tolerance_cm"])

    cap = cv2.VideoCapture(str(video_path))
    frames = []
    while True:
        ok, fr = cap.read()
        if not ok:
            break
        frames.append(fr)
    cap.release()
    H, W = frames[0].shape[:2]

    frame0 = np.mean(np.stack(frames[:10], axis=0).astype(np.float32), axis=0).astype(np.uint8)
    bow0 = oracle.detect_bowtie_fiducials(frame0)
    K, R_cw, t_cw, direct_mask = oracle.calibrate_camera_from_frame0(frame0, bow0)
    base_mirrors = oracle.discover_four_curved_mirrors(K, R_cw, t_cw, bow0[~direct_mask])
    init_pucks, c_puck_bgr = oracle.detect_and_identify_initial_pucks(frame0, K, R_cw, t_cw)
    t_floor, valid_t = oracle.extract_open_terrazzo_floor(frame0, K, R_cw, t_cw, init_pucks)

    ref_end = frames[-1][int(0.58 * H) : int(0.84 * H), int(0.30 * W) : int(0.70 * W)].astype(np.float32)
    closed_start = 54
    for fi in range(28, len(frames) - 20):
        patch = frames[fi][int(0.58 * H) : int(0.84 * H), int(0.30 * W) : int(0.70 * W)].astype(np.float32)
        if float(np.mean(np.abs(patch - ref_end))) < 2.0:
            closed_start = fi
            break

    tilts, dsurfs = oracle.track_dynamic_mirror_poses(frames, closed_start, K, R_cw, t_cw, base_mirrors)
    planar_specs = fit_planar_mirrors_from_open(K, R_cw, t_cw, bow0[~direct_mask], base_mirrors)

    results = {}
    # 1-2. Blind baselines
    results["blind_arena_center"] = eval_pred(np.tile([0.0, 19.0], (NUM_PUCKS, 1)), gt_pucks, tol)
    results["blind_initial_positions"] = eval_pred(np.array([init_pucks[i] for i in range(1, NUM_PUCKS + 1)]), gt_pucks, tol)
    # 3. Classical bg50 + 2D Hungarian
    results["classical_bg50_2d_hungarian"] = eval_pred(
        run_2d_bg50_hungarian_baseline(frames, K, R_cw, t_cw, init_pucks, closed_start), gt_pucks, tol
    )
    # 4. Planar-mirror assumption (kappa=0 flat planes, static LUT)
    results["planar_mirror_assumption"] = eval_pred(
        run_ablation_tracker(
            frames, closed_start, K, R_cw, t_cw, init_pucks, c_puck_bgr, t_floor, valid_t,
            mirror_builder=lambda _fi: [PlanarMirrorApprox(p["az_in"], p["d_surf"], p["s_mid"], p["tilt"]) for p in planar_specs],
            allowed_depths=(1, 2, 3), static_lut=True,
        ),
        gt_pucks, tol,
    )
    # 5. Static curved-mirror assumption (exact curved mirrors frozen at tilt0, static LUT)
    results["static_curved_mirror_assumption"] = eval_pred(
        run_ablation_tracker(
            frames, closed_start, K, R_cw, t_cw, init_pucks, c_puck_bgr, t_floor, valid_t,
            mirror_builder=lambda _fi: [
                oracle.CalibratedConvexCylMirror(m["az_in"], m["d_surf0"], m["s_mid"], m["tilt0"], m["kappa"])
                for m in base_mirrors
            ],
            allowed_depths=(1, 2, 3), static_lut=True,
        ),
        gt_pucks, tol,
    )
    # 6. Dynamic curved mirrors + terrazzo cancellation, 1st-order reflections ONLY
    results["dynamic_curved_depth1_only"] = eval_pred(
        run_ablation_tracker(
            frames, closed_start, K, R_cw, t_cw, init_pucks, c_puck_bgr, t_floor, valid_t,
            mirror_builder=lambda fi: [
                oracle.CalibratedConvexCylMirror(base_mirrors[i]["az_in"], dsurfs[fi, i], base_mirrors[i]["s_mid"], tilts[fi, i], base_mirrors[i]["kappa"])
                for i in range(4)
            ],
            allowed_depths=(1,), static_lut=False,
        ),
        gt_pucks, tol,
    )
    # 7. Full pure video-only dynamic curved multi-order (depths 1+2+3)
    results["full_video_only_dynamic_curved_multi_order"] = eval_pred(
        run_ablation_tracker(
            frames, closed_start, K, R_cw, t_cw, init_pucks, c_puck_bgr, t_floor, valid_t,
            mirror_builder=lambda fi: [
                oracle.CalibratedConvexCylMirror(base_mirrors[i]["az_in"], dsurfs[fi, i], base_mirrors[i]["s_mid"], tilts[fi, i], base_mirrors[i]["kappa"])
                for i in range(4)
            ],
            allowed_depths=(1, 2, 3), static_lut=False,
        ),
        gt_pucks, tol,
    )

    print("\n=== v2 Anti-Shortcut & Ablation Results ===")
    print(json.dumps(results, indent=2))
    out_path = TASK_DIR / "authoring" / "ablation_results.json"
    out_path.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")

    for k in (
        "blind_arena_center",
        "blind_initial_positions",
        "classical_bg50_2d_hungarian",
        "planar_mirror_assumption",
        "static_curved_mirror_assumption",
        "dynamic_curved_depth1_only",
    ):
        assert results[k]["reward"] == 0, f"Shortcut/ablation {k} unexpectedly passed!"
    assert results["full_video_only_dynamic_curved_multi_order"]["reward"] == 1, "Full v2 solver did not pass!"
    print("\nALL 7 v2 ANTI-SHORTCUT & ABLATION CHECKS PASSED!")


if __name__ == "__main__":
    main()
