#!/usr/bin/env python3
"""100% pure video-only reference oracle solver for VLE task `phys-mirror-chamber-001` (v2).

Zero hidden parameters:
  - Camera intrinsics & extrinsics (K, R_cw, t_cw) are calibrated solely from Frame 0
    permanent z=0 bowtie fiducials and vertical brass calibration posts.
  - All 4 convex circular-cylinder mirrors (azimuth, offset, crest position, base tilt,
    and curvature radius R_m) are blindly discovered and refined solely from Frame 0
    reflected bowties via exact 1D Fermat cylindrical reflection.
  - Stationary speckled terrazzo floor texture T_floor(x, y) and matte ceramic puck color
    are extracted directly from Frame 0; initial puck IDs 1..8 are identified via cobalt-ink
    detection and perspective-rectified template matching.
  - Across all closed-hood frames (t = 2.25-15.00 s), all 4 continuously articulating
    mirror tilts are tracked per frame from moving reflected hood-roof (z=18.2 cm) and
    perimeter bowties, smoothed, and used for per-frame vectorized multi-bounce curved
    raytracing (depths 1..3) to cancel the moving terrazzo background and track all 8
    tightly braided identical pucks to sub-centimeter accuracy.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.optimize import least_squares, linear_sum_assignment
from scipy.signal import savgol_filter

# Publicly stated breadboard & hood calibration landmarks from instruction.md (cm)
FLOOR_FID_XY = np.array([
    (-25.0, -10.0), (-15.0, -10.0), (-5.0, -10.0), (5.0, -10.0), (15.0, -10.0), (25.0, -10.0),
    (-25.0,   0.0), (-15.0,   0.0), ( 0.0,  0.0), (15.0,  0.0), (25.0,   0.0),
    (-21.0,   9.0), (-21.0,  16.0), (-21.0, 23.0), (-21.0, 30.0),
    ( 21.0,   9.0), ( 21.0,  16.0), ( 21.0, 23.0), ( 21.0, 30.0),
    (-16.0,  34.0), ( -8.0,  34.0), ( 0.0, 34.0), ( 8.0, 34.0), (16.0, 34.0),
], dtype=np.float64)

ROOF_X_MIN, ROOF_X_MAX = -19.5, 19.5
ROOF_Y_MIN, ROOF_Y_MAX = 2.5, 24.0
ROOF_Z_TOP = 18.2

ROOF_FID_XYZ = np.array([
    (-15.0,  6.5, ROOF_Z_TOP), (-5.0,  6.5, ROOF_Z_TOP), (5.0,  6.5, ROOF_Z_TOP), (15.0,  6.5, ROOF_Z_TOP),
    (-15.0, 20.5, ROOF_Z_TOP), (-5.0, 20.5, ROOF_Z_TOP), (5.0, 20.5, ROOF_Z_TOP), (15.0, 20.5, ROOF_Z_TOP),
], dtype=np.float64)

POST_XY = np.array([(-25.0, -5.0), (25.0, -5.0), (-19.0, 34.0), (19.0, 34.0)], dtype=np.float64)
POST_TOP_Z = 12.0
PUCK_RADIUS_CM = 1.50
PUCK_HEIGHT_CM = 1.40
NUM_PUCKS = 8


def normalize(v: np.ndarray) -> np.ndarray:
    n = np.linalg.norm(v, axis=-1, keepdims=True)
    return v / np.maximum(n, 1e-12)


def project_3d(K: np.ndarray, R_cw: np.ndarray, t_cw: np.ndarray, pts_w: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    pc = (R_cw @ pts_w.T).T + t_cw[None, :]
    z = pc[:, 2]
    u = K[0, 0] * pc[:, 0] / np.maximum(z, 1e-6) + K[0, 2]
    v = K[1, 1] * pc[:, 1] / np.maximum(z, 1e-6) + K[1, 2]
    return np.stack([u, v], axis=1), z


def detect_bowtie_fiducials(img_bgr: np.ndarray, v_max: int | None = None) -> np.ndarray:
    """Detect all 2x2 black-and-white bowtie saddle centers via negative Hessian determinant
    and projective-invariant 180-deg ring symmetry (immune to terrazzo floor clutter)."""
    gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)
    H, W = gray.shape
    roi_h = H if v_max is None else min(H, v_max)
    g_f = gray[:roi_h].astype(np.float32)

    saddle_map = np.zeros_like(g_f)
    for sig in (1.0, 1.8):
        gb = cv2.GaussianBlur(g_f, (0, 0), sig)
        ixx = cv2.Sobel(gb, cv2.CV_32F, 2, 0, ksize=3)
        iyy = cv2.Sobel(gb, cv2.CV_32F, 0, 2, ksize=3)
        ixy = cv2.Sobel(gb, cv2.CV_32F, 1, 1, ksize=3)
        s = np.maximum(0.0, ixy * ixy - ixx * iyy) * (sig ** 4)
        saddle_map = np.maximum(saddle_map, s)

    dil = cv2.dilate(saddle_map, np.ones((5, 5), np.uint8))
    peaks = (saddle_map == dil) & (saddle_map > 3200.0)
    ys_p, xs_p = np.where(peaks)

    ang = np.linspace(0.0, 2.0 * math.pi, 16, endpoint=False)
    e2 = np.exp(2j * ang)
    e1 = np.exp(1j * ang)
    pts = []
    for x, y in zip(xs_p.tolist(), ys_p.tolist()):
        if x < 7 or x >= W - 7 or y < 7 or y >= roi_h - 7:
            continue
        best_sc = -1.0
        for rad in (2.5, 3.8, 5.5):
            xs = np.clip(np.round(x + rad * np.cos(ang)).astype(int), 0, W - 1)
            ys = np.clip(np.round(y + rad * np.sin(ang)).astype(int), 0, roi_h - 1)
            ring = g_f[ys, xs]
            q75, q25 = np.percentile(ring, [75, 25])
            if q75 - q25 < 62.0:
                continue
            rmin, rmax = float(ring.min()), float(ring.max())
            span = rmax - rmin
            if span < 100.0 or rmin > 76.0 or rmax < 145.0:
                continue
            c2 = float(abs(np.mean(ring * e2)))
            c1 = float(abs(np.mean(ring * e1)))
            sym_err = float(np.mean(np.abs(ring[:8] - ring[8:]))) / span
            if sym_err < 0.23 and c2 > 20.0 and c2 > 2.3 * c1:
                sc = c2 * (0.35 - sym_err)
                if sc > best_sc:
                    best_sc = sc
        if best_sc > 0.0:
            pts.append([float(x), float(y), best_sc])

    if not pts:
        return np.zeros((0, 2), dtype=np.float64)
    pts.sort(key=lambda p: -p[2])
    kept: list[tuple[float, float]] = []
    for x, y, _ in pts:
        if all((x - kx) ** 2 + (y - ky) ** 2 > 49.0 for kx, ky in kept):
            kept.append((x, y))
    corners = np.ascontiguousarray(kept, dtype=np.float32).reshape(-1, 1, 2)
    term = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 40, 0.01)
    cv2.cornerSubPix(gray, corners, (3, 3), (-1, -1), term)
    return corners.reshape(-1, 2).astype(np.float64)


def calibrate_camera_from_frame0(
    img_bgr: np.ndarray, all_bowties: np.ndarray
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Calibrate pinhole camera (K, R_cw, t_cw) purely from 0-bounce floor bowties & brass posts."""
    H, W = img_bgr.shape[:2]
    bottom = all_bowties[(all_bowties[:, 1] > 0.82 * H) & (all_bowties[:, 1] < 0.96 * H)]
    best_triplet = None
    best_sym = 1e9
    for ic in range(len(bottom)):
        uc, vc = bottom[ic]
        if abs(uc - 0.5 * W) > 0.15 * W:
            continue
        row = bottom[np.abs(bottom[:, 1] - vc) < 4.5]
        lefts = row[row[:, 0] < uc - 60.0]
        rights = row[row[:, 0] > uc + 60.0]
        for pl in lefts:
            dl = uc - pl[0]
            for pr in rights:
                dr = pr[0] - uc
                if 100.0 <= dl <= 260.0 and abs(dl - dr) < 8.0:
                    sym_cost = abs(dl - dr) + abs(pl[1] - pr[1]) + 0.02 * abs(dl - 180.0)
                    if sym_cost < best_sym:
                        best_sym = sym_cost
                        best_triplet = np.vstack([pl, bottom[ic], pr])
    assert best_triplet is not None, f"Could not locate symmetric front-apron y=0 triplet (found {len(bottom)} bottom pts)"
    front_world = np.array([(-15.0, 0.0), (0.0, 0.0), (15.0, 0.0)], dtype=np.float64)

    mid = all_bowties[(all_bowties[:, 1] > 0.55 * H) & (all_bowties[:, 1] < 0.85 * H)]
    best_H = None
    best_inliers = -1
    cand_world_pairs = [
        (np.array([-21.0, 9.0]), np.array([21.0, 9.0])),
        (np.array([-21.0, 16.0]), np.array([21.0, 16.0])),
        (np.array([-21.0, 23.0]), np.array([21.0, 23.0])),
        (np.array([-16.0, 34.0]), np.array([16.0, 34.0])),
        (np.array([ -8.0, 34.0]), np.array([ 8.0, 34.0])),
    ]
    w_all_h = np.hstack([FLOOR_FID_XY, np.ones((len(FLOOR_FID_XY), 1))])
    for a in range(len(mid)):
        for b in range(a + 1, len(mid)):
            if abs(mid[a, 1] - mid[b, 1]) > 5.0:
                continue
            pL, pR = (mid[a], mid[b]) if mid[a, 0] < mid[b, 0] else (mid[b], mid[a])
            if pR[0] - pL[0] < 50.0:
                continue
            for wL, wR in cand_world_pairs:
                src = np.vstack([front_world, wL, wR])
                dst = np.vstack([best_triplet, pL, pR])
                H_try, _ = cv2.findHomography(src, dst, 0)
                if H_try is None:
                    continue
                ph = (H_try @ w_all_h.T).T
                if np.any(ph[:, 2] <= 1e-4):
                    continue
                puv = ph[:, :2] / ph[:, 2:3]
                in_c = 0
                for uv_p in puv:
                    if 4 <= uv_p[0] < W - 4 and 4 <= uv_p[1] < H - 4:
                        if float(np.min(np.linalg.norm(all_bowties - uv_p, axis=1))) < 4.0:
                            in_c += 1
                if in_c > best_inliers:
                    best_inliers = in_c
                    best_H = H_try
    assert best_H is not None and best_inliers >= 10, f"Floor homography failed (best_inliers={best_inliers})"

    H_floor = best_H
    pred_h = (H_floor @ w_all_h.T).T
    pred_uv = pred_h[:, :2] / pred_h[:, 2:3]
    matched_w, matched_uv, direct_det_idx = [], [], []
    for i, uv_p in enumerate(pred_uv):
        if 4 <= uv_p[0] < W - 4 and 4 <= uv_p[1] < H - 4:
            dists = np.linalg.norm(all_bowties - uv_p, axis=1)
            j = int(np.argmin(dists))
            if dists[j] < 3.0:
                matched_w.append(FLOOR_FID_XY[i])
                matched_uv.append(all_bowties[j])
                direct_det_idx.append(j)
    matched_w_arr = np.array(matched_w, dtype=np.float64)
    matched_uv_arr = np.array(matched_uv, dtype=np.float64)
    H_floor, rmask = cv2.findHomography(matched_w_arr, matched_uv_arr, cv2.RANSAC, 1.8)
    in_m = rmask.ravel().astype(bool)
    matched_w_arr = matched_w_arr[in_m]
    matched_uv_arr = matched_uv_arr[in_m]
    H_floor, _ = cv2.findHomography(matched_w_arr, matched_uv_arr, 0)

    # Exact Zhang single-view focal length decomposition using equal-scale constraint ||K^-1 h1|| = ||K^-1 h2||
    # (non-degenerate even under symmetric camera placement where h1[2] ~ 0!)
    cx, cy = W / 2.0, H / 2.0
    T_inv = np.array([[1.0, 0.0, -cx], [0.0, 1.0, -cy], [0.0, 0.0, 1.0]], dtype=np.float64)
    Hn = T_inv @ H_floor
    h1, h2, h3 = Hn[:, 0], Hn[:, 1], Hn[:, 2]
    num_f = (h1[0] ** 2 + h1[1] ** 2) - (h2[0] ** 2 + h2[1] ** 2)
    den_f = (h2[2] ** 2) - (h1[2] ** 2)
    f0 = math.sqrt(num_f / den_f) if (abs(den_f) > 1e-12 and num_f / den_f > 1e4) else 760.0
    f0 = float(np.clip(f0, 500.0, 1200.0))

    K_init = np.array([[f0, 0.0, cx], [0.0, f0, cy], [0.0, 0.0, 1.0]], dtype=np.float64)
    Kinv_H = np.linalg.inv(K_init) @ H_floor
    lam = 0.5 * (np.linalg.norm(Kinv_H[:, 0]) + np.linalg.norm(Kinv_H[:, 1]))
    r1 = Kinv_H[:, 0] / lam
    r2 = Kinv_H[:, 1] / lam
    t_init = Kinv_H[:, 2] / lam
    if t_init[2] < 0:
        r1, r2, t_init = -r1, -r2, -t_init
    r3 = np.cross(r1, r2)
    U_r, _, Vt_r = np.linalg.svd(np.column_stack([r1, r2, r3]))
    R_init = U_r @ Vt_r
    if np.linalg.det(R_init) < 0:
        U_r[:, -1] *= -1
        R_init = U_r @ Vt_r

    # Detect foreground vertical brass calibration post top caps at (-25,-5,12) and (25,-5,12)
    pts_3d = [np.array([x, y, 0.0]) for x, y in matched_w_arr]
    pts_2d = [uv for uv in matched_uv_arr]
    hsv = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2HSV)
    brass_score = (
        (img_bgr[:, :, 2].astype(np.float32) - img_bgr[:, :, 0].astype(np.float32))
        + 0.5 * (img_bgr[:, :, 1].astype(np.float32) - img_bgr[:, :, 0].astype(np.float32))
    ) * (hsv[:, :, 1] > 30).astype(np.float32)

    for px, py in POST_XY[:2]:
        pt_top = np.array([[px, py, POST_TOP_Z]], dtype=np.float64)
        uv_pred, _ = project_3d(K_init, R_init, t_init, pt_top)
        u0, v0 = int(round(uv_pred[0, 0])), int(round(uv_pred[0, 1]))
        x0, x1 = max(0, u0 - 18), min(W, u0 + 19)
        y0, y1 = max(0, v0 - 28), min(H, v0 + 22)
        patch = brass_score[y0:y1, x0:x1]
        ys_b, xs_b = np.where(patch > 45.0)
        if len(xs_b) >= 6:
            pts_3d.append(np.array([px, py, POST_TOP_Z], dtype=np.float64))
            pts_2d.append(np.array([x0 + float(xs_b.mean()), y0 + float(ys_b.mean())], dtype=np.float64))

    P3 = np.array(pts_3d, dtype=np.float64)
    P2 = np.array(pts_2d, dtype=np.float64)
    rvec0, _ = cv2.Rodrigues(R_init)
    x0_opt = np.concatenate([[f0], rvec0.ravel(), t_init.ravel()])

    def cam_resid(x: np.ndarray) -> np.ndarray:
        f_cur = float(x[0])
        K_c = np.array([[f_cur, 0.0, cx], [0.0, f_cur, cy], [0.0, 0.0, 1.0]])
        R_c, _ = cv2.Rodrigues(x[1:4])
        uv_c, _ = project_3d(K_c, R_c, x[4:7], P3)
        return (uv_c - P2).ravel()

    res = least_squares(cam_resid, x0_opt, method="lm")
    f_fin = float(res.x[0])
    K_fin = np.array([[f_fin, 0.0, cx], [0.0, f_fin, cy], [0.0, 0.0, 1.0]])
    R_fin, _ = cv2.Rodrigues(res.x[1:4])
    t_fin = res.x[4:7]
    C_fin = -R_fin.T @ t_fin

    # Mark direct floor detections so Stage 2 inspects only reflected bowties
    uv_all_dir, _ = project_3d(K_fin, R_fin, t_fin, np.hstack([FLOOR_FID_XY, np.zeros((len(FLOOR_FID_XY), 1))]))
    direct_mask = np.zeros(len(all_bowties), dtype=bool)
    for k, pt in enumerate(all_bowties):
        if float(np.min(np.linalg.norm(uv_all_dir - pt, axis=1))) < 6.0:
            direct_mask[k] = True

    uv_chk, _ = project_3d(K_fin, R_fin, t_fin, P3[: len(matched_w_arr)])
    rmse_f = math.sqrt(float(np.mean(np.sum((uv_chk - P2[: len(matched_w_arr)]) ** 2, axis=1))))
    print(f"[Stage 1] Calibrated camera ({len(matched_w_arr)} floor + {len(P3)-len(matched_w_arr)} post pts): f={f_fin:.2f} px, C=({C_fin[0]:+.2f}, {C_fin[1]:+.2f}, {C_fin[2]:+.2f}) cm, floor RMSE={rmse_f:.3f} px")
    return K_fin, R_fin, t_fin, direct_mask


def cylinder_frame(az_in: float, tilt_deg: float):
    h_in = np.array([math.cos(az_in), math.sin(az_in), 0.0], dtype=np.float64)
    x_axis = np.array([math.sin(az_in), -math.cos(az_in), 0.0], dtype=np.float64)
    rad = math.radians(tilt_deg)
    y_axis = np.array([math.sin(rad) * h_in[0], math.sin(rad) * h_in[1], math.cos(rad)], dtype=np.float64)
    z_axis = np.array([math.cos(rad) * h_in[0], math.cos(rad) * h_in[1], -math.sin(rad)], dtype=np.float64)
    R_lw = np.vstack([x_axis, y_axis, z_axis])
    return h_in, x_axis, y_axis, z_axis, R_lw


def fermat_reflect_on_cylinder(
    C_w: np.ndarray,
    P_w: np.ndarray,
    az_in: float,
    d_surf: float,
    s_mid: float,
    tilt_deg: float,
    kappa: float,
) -> tuple[np.ndarray, np.ndarray]:
    """Exact 1D vectorized Fermat reflection points Q_w on a convex circular cylinder."""
    _, x_axis, y_axis, z_axis, R_lw = cylinder_frame(az_in, tilt_deg)
    Q0 = -d_surf * z_axis + s_mid * x_axis
    if abs(kappa) < 1e-9:
        c_dist = float(np.dot(z_axis, C_w)) + d_surf
        p_dist = P_w @ z_axis + d_surf
        P_ref = P_w - 2.0 * p_dist[:, None] * z_axis[None, :]
        Q_w = C_w[None, :] + (c_dist / np.maximum(c_dist + p_dist, 1e-6))[:, None] * (P_ref - C_w[None, :])
        return Q_w, (p_dist > 0.5)

    R = 1.0 / kappa
    axis_orig = Q0 - R * z_axis
    C_l = R_lw @ (C_w - axis_orig)
    P_l = (P_w - axis_orig[None, :]) @ R_lw.T

    N = len(P_w)
    lo = np.full(N, -0.55, dtype=np.float64)
    hi = np.full(N,  0.55, dtype=np.float64)
    gr = (math.sqrt(5.0) - 1.0) * 0.5

    def eval_L(phi: np.ndarray) -> np.ndarray:
        qx = R * np.sin(phi)
        qz = R * np.cos(phi)
        rc = np.hypot(C_l[0] - qx, C_l[2] - qz)
        rp = np.hypot(P_l[:, 0] - qx, P_l[:, 2] - qz)
        return np.hypot(rc + rp, C_l[1] - P_l[:, 1])

    x1 = hi - gr * (hi - lo)
    x2 = lo + gr * (hi - lo)
    f1 = eval_L(x1)
    f2 = eval_L(x2)
    for _ in range(42):
        go_left = f1 < f2
        hi = np.where(go_left, x2, hi)
        lo = np.where(go_left, lo, x1)
        x2_new = np.where(go_left, x1, lo + gr * (hi - lo))
        x1_new = np.where(go_left, hi - gr * (hi - lo), x2)
        f2_new = np.where(go_left, f1, eval_L(x2_new))
        f1_new = np.where(go_left, eval_L(x1_new), f2)
        x1, x2, f1, f2 = x1_new, x2_new, f1_new, f2_new

    phi = 0.5 * (lo + hi)
    qx = R * np.sin(phi)
    qz = R * np.cos(phi)
    rc = np.hypot(C_l[0] - qx, C_l[2] - qz)
    rp = np.hypot(P_l[:, 0] - qx, P_l[:, 2] - qz)
    qy = (C_l[1] * rp + P_l[:, 1] * rc) / np.maximum(rc + rp, 1e-6)
    Q_l = np.stack([qx, qy, qz], axis=1)
    Q_w = axis_orig[None, :] + Q_l @ R_lw
    rad_p = np.hypot(P_l[:, 0], P_l[:, 2])
    valid = (rad_p > R + 0.5) & (Q_w[:, 2] > -0.5) & (Q_w[:, 2] < 45.0) & (np.abs(qx) < 22.0)
    return Q_w, valid


def discover_four_curved_mirrors(
    K: np.ndarray, R_cw: np.ndarray, t_cw: np.ndarray, refl_bowties: np.ndarray
) -> list[dict]:
    """Blindly discover and fit all 4 curved convex cylindrical mirrors purely from open-frame reflected bowties!
    Returns canonical list [M_L, M_BL, M_BR, M_R] sorted left-to-right by cos(az_in) descending."""
    C_w = -R_cw.T @ t_cw
    K_inv = np.linalg.inv(K)
    X_w = np.hstack([FLOOR_FID_XY, np.zeros((len(FLOOR_FID_XY), 1))])
    N = len(X_w)
    M = len(refl_bowties)
    rays = np.array([normalize(R_cw.T @ (K_inv @ np.array([u, v, 1.0]))) for u, v in refl_bowties])
    arena_center = np.array([0.0, 18.0, 0.0], dtype=np.float64)

    # Step 1: Blind coarse flat-mirror Hough search (wide tolerance to capture curved mirror tangent planes!)
    candidates: list[tuple[int, float, float, float, float]] = []
    for az_deg in range(-174, 8, 4):
        az = math.radians(az_deg)
        for tilt_deg in (10.0, 12.0, 14.0, 16.0, 18.0):
            _, x_a, _, z_a, _ = cylinder_frame(az, tilt_deg)
            r_dot_n = rays @ z_a
            valid_r = r_dot_n < -0.05
            if not np.any(valid_r):
                continue
            rays_v = rays[valid_r]
            A_cross = np.cross(rays_v, z_a[None, :])
            den = np.sum(A_cross * A_cross, axis=1)
            ok = den > 1e-6
            if not np.any(ok):
                continue
            rays_ok = rays_v[ok]
            A_ok = A_cross[ok]
            den_ok = den[ok]
            rdn_ok = r_dot_n[valid_r][ok]
            cn = float(np.dot(z_a, C_w))
            d_votes = []
            s_votes = []
            for fi in range(N):
                xw = X_w[fi]
                diff = xw - C_w
                w = np.cross(rays_ok, diff[None, :])
                s_val = np.sum(w * A_ok, axis=1) / den_ok
                resid = np.linalg.norm(w - s_val[:, None] * A_ok, axis=1) / np.maximum(np.linalg.norm(diff), 1.0)
                hit_ok = (resid < 0.032) & (s_val > 3.0)
                if not np.any(hit_ok):
                    continue
                s_h = s_val[hit_ok]
                d_val = 0.5 * s_h - float(np.dot(xw, z_a))
                t_hit = -(cn + d_val) / rdn_ok[hit_ok]
                q_hit = C_w[None, :] + t_hit[:, None] * rays_ok[hit_ok]
                good = (
                    (d_val > 20.0) & (d_val < 52.0) & (cn + d_val > 5.0)
                    & (q_hit[:, 2] >= 1.0) & (q_hit[:, 2] <= 44.0)
                    & (q_hit[:, 1] >= -1.0) & (q_hit[:, 1] <= 46.0)
                    & (np.abs(q_hit[:, 0]) <= 38.0)
                )
                if np.any(good):
                    d_votes.append(d_val[good])
                    s_votes.append(q_hit[good] @ x_a)
            if not d_votes:
                continue
            dv = np.concatenate(d_votes)
            sv = np.concatenate(s_votes)
            if len(dv) < 5:
                continue
            bins = np.arange(float(dv.min()) - 1.5, float(dv.max()) + 3.0, 2.0)
            if len(bins) < 2:
                continue
            hist, edges = np.histogram(dv, bins=bins)
            top_bins = np.argsort(hist)[::-1][:2]
            for b_idx in top_bins:
                if hist[b_idx] < 4:
                    continue
                d_est = 0.5 * (edges[b_idx] + edges[b_idx + 1])
                in_bin = np.abs(dv - d_est) <= 2.5
                s_mid0 = float(np.median(sv[in_bin])) if np.any(in_bin) else float(np.dot(arena_center, x_a))
                # Score with nominal curved radius R=85 cm (kappa=0.0118) using 14 px gate
                Q_c, val_c = fermat_reflect_on_cylinder(C_w, X_w, az, d_est, s_mid0, tilt_deg, 0.0118)
                uv_c, _ = project_3d(K, R_cw, t_cw, Q_c)
                in_tight = sum(
                    1 for fi in range(N)
                    if val_c[fi] and float(np.min(np.linalg.norm(refl_bowties - uv_c[fi], axis=1))) < 14.0
                )
                if in_tight >= 5:
                    candidates.append((in_tight * 10 + int(hist[b_idx]), az, d_est, s_mid0, tilt_deg))

    # Keep up to 3 best-scoring candidates per 15-degree azimuth sector
    candidates.sort(key=lambda c: -c[0])
    pruned: list[tuple[int, float, float, float, float]] = []
    for c in candidates:
        near = sum(1 for p in pruned if abs(math.atan2(math.sin(c[1] - p[1]), math.cos(c[1] - p[1]))) < math.radians(15.0))
        if near < 3:
            pruned.append(c)
    candidates = pruned
    discovered: list[dict] = []
    used_det = np.zeros(M, dtype=bool)

    for _, az0, d0, sm0, t0 in candidates:
        if any(abs(math.atan2(math.sin(az0 - m["az_in"]), math.cos(az0 - m["az_in"]))) < math.radians(24.0) for m in discovered):
            continue
        best_fit = None
        for kap0 in (0.012, 0.009, 0.015):
            cur_p = [az0, d0, sm0, t0, kap0]
            ok_run = True
            for thresh, nfev in ((28.0, 20), (13.0, 25), (5.5, 25), (2.3, 45)):
                Q_c, val_c = fermat_reflect_on_cylinder(C_w, X_w, *cur_p)
                uv_c, _ = project_3d(K, R_cw, t_cw, Q_c)
                pw, pq = [], []
                for i in range(N):
                    if not val_c[i]:
                        continue
                    dists = np.where(used_det, 1e9, np.linalg.norm(refl_bowties - uv_c[i], axis=1))
                    j = int(np.argmin(dists))
                    if dists[j] < thresh:
                        pw.append(X_w[i])
                        pq.append(refl_bowties[j])
                if len(pw) < 6:
                    ok_run = False
                    break
                pw_a, pq_a = np.array(pw), np.array(pq)
                r_opt = least_squares(
                    lambda params, a=pw_a, b=pq_a: (
                        project_3d(K, R_cw, t_cw, fermat_reflect_on_cylinder(C_w, a, *params)[0])[0] - b
                    ).ravel(),
                    cur_p,
                    bounds=([-math.pi, 10.0, -45.0, 3.0, 1e-4], [math.pi, 55.0, 45.0, 28.0, 0.025]),
                    x_scale=[0.1, 10.0, 10.0, 5.0, 0.005],
                    diff_step=1e-3,
                    method="trf",
                    loss="soft_l1",
                    f_scale=0.8,
                    max_nfev=nfev,
                )
                cur_p = r_opt.x.tolist()
            if not ok_run:
                continue
            Q_f, val_f = fermat_reflect_on_cylinder(C_w, X_w, *cur_p)
            uv_f, _ = project_3d(K, R_cw, t_cw, Q_f)
            fin_j, fin_w, errs = [], [], []
            for i in range(N):
                if not val_f[i]:
                    continue
                dists = np.where(used_det, 1e9, np.linalg.norm(refl_bowties - uv_f[i], axis=1))
                j = int(np.argmin(dists))
                if dists[j] < 2.2:
                    fin_j.append(j)
                    fin_w.append(X_w[i, :2])
                    errs.append(float(dists[j]))
            if len(fin_j) >= 7:
                fw = np.array(fin_w)
                sv = np.linalg.svd(fw - fw.mean(axis=0), compute_uv=False)
                rmse = math.sqrt(float(np.mean(np.square(errs))))
                if sv[1] > 3.5 and rmse < 0.90:
                    if best_fit is None or (len(fin_j), -rmse) > (best_fit[0], -best_fit[1]):
                        best_fit = (len(fin_j), rmse, cur_p, fin_j)
                    if len(fin_j) >= 9 and rmse < 0.75:
                        break

        if best_fit is not None:
            nin, rmse, fp, fin_j = best_fit
            for j in fin_j:
                used_det[j] = True
            az_e, d_e, s_e, t0_e, kap_e = fp
            _, x_e, y_e, z_e, _ = cylinder_frame(az_e, t0_e)
            Q_cr = -d_e * z_e + s_e * x_e
            # Reference floor hinge anchor point on z=0 directly along cylinder generator
            p_hinge = Q_cr - (Q_cr[2] / y_e[2]) * y_e
            discovered.append({
                "az_in": az_e,
                "d_surf0": d_e,
                "s_mid": s_e,
                "tilt0": t0_e,
                "kappa": kap_e,
                "radius": 1.0 / kap_e,
                "p_hinge": p_hinge,
                "inliers": nin,
                "rmse": rmse,
            })
            print(
                f"  [Curved Mirror #{len(discovered)}] az={math.degrees(az_e):+6.2f} deg, "
                f"tilt0={t0_e:5.2f} deg, R={1.0/kap_e:5.2f} cm, inliers={nin:2d}, RMSE={rmse:.3f} px"
            )
            if len(discovered) == 4:
                break

    assert len(discovered) == 4, f"Expected 4 curved mirrors, discovered {len(discovered)}"
    # Canonical sort left-to-right by cos(az_in) descending (M_L has h_in_x > +0.8, M_R has h_in_x < -0.8)
    discovered.sort(key=lambda m: -math.cos(m["az_in"]))
    return discovered


def detect_and_identify_initial_pucks(
    img_bgr: np.ndarray, K: np.ndarray, R_cw: np.ndarray, t_cw: np.ndarray
) -> tuple[dict[int, np.ndarray], np.ndarray]:
    """Detect all 8 initial numbered pucks on the speckled terrazzo floor in Frame 0 via cobalt-ink
    chrominance (B - R), identify digits 1..8, and sample the neutral matte ceramic top color C_puck."""
    H, W = img_bgr.shape[:2]
    corners_w = np.array([
        [-16.0,  8.0, PUCK_HEIGHT_CM],
        [ 16.0,  8.0, PUCK_HEIGHT_CM],
        [ 16.0, 30.0, PUCK_HEIGHT_CM],
        [-16.0, 30.0, PUCK_HEIGHT_CM],
    ], dtype=np.float64)
    uv_poly, _ = project_3d(K, R_cw, t_cw, corners_w)
    mask = np.zeros((H, W), dtype=np.uint8)
    cv2.fillConvexPoly(mask, np.round(uv_poly).astype(np.int32), 255)

    # Neutral terrazzo has B - R <= 5; cobalt numerals 1..8 have crisp B - R >= 14!
    b_minus_r = img_bgr[:, :, 0].astype(np.float32) - img_bgr[:, :, 2].astype(np.float32)
    bw = ((b_minus_r > 14.0) & (mask > 0)).astype(np.uint8) * 255
    # Dilate slightly so numeral and underline merge into 1 clean component per puck
    bw = cv2.dilate(bw, np.ones((7, 7), np.uint8))
    num_l, labels, stats, centroids = cv2.connectedComponentsWithStats(bw)

    cands = []
    for k in range(1, num_l):
        area = int(stats[k, cv2.CC_STAT_AREA])
        if 35 <= area <= 2500:
            ys, xs = np.where(labels == k)
            w_px = np.maximum(b_minus_r[ys, xs], 1.0)
            u_c = float(np.sum(xs * w_px) / np.sum(w_px))
            v_c = float(np.sum(ys * w_px) / np.sum(w_px))
            cands.append((area, u_c, v_c))
    cands.sort(key=lambda c: -c[0])
    assert len(cands) >= NUM_PUCKS, f"Expected {NUM_PUCKS} initial cobalt-numbered pucks, found {len(cands)}"
    cands = cands[:NUM_PUCKS]

    C = -R_cw.T @ t_cw
    K_inv = np.linalg.inv(K)
    puck_xy_list: list[np.ndarray] = []
    for _, u_c, v_c in cands:
        ray = normalize(R_cw.T @ (K_inv @ np.array([u_c, v_c, 1.0])))
        t_hit = (PUCK_HEIGHT_CM - C[2]) / ray[2]
        pw = C + t_hit * ray
        puck_xy_list.append(pw[:2])

    # Render reference digit templates 1..8 (underlined bold) on 64x64 matching physical cap ratio
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 34)
    except Exception:
        font = ImageFont.load_default(size=34)
    templates = {}
    for d in range(1, NUM_PUCKS + 1):
        im_t = Image.new("L", (64, 64), 0)
        dr_t = ImageDraw.Draw(im_t)
        s = str(d)
        bb = dr_t.textbbox((0, 0), s, font=font)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        dr_t.text(((64 - tw) // 2 - bb[0], (64 - th) // 2 - bb[1] - 2), s, fill=255, font=font)
        dr_t.rectangle([23, 48, 41, 51], fill=255)
        arr_t = cv2.GaussianBlur(np.array(im_t, dtype=np.float32), (3, 3), 0.7)
        arr_t = (arr_t - arr_t.mean()) / max(float(arr_t.std()), 1e-6)
        templates[d] = arr_t

    dst_pts = np.array([[0, 0], [63, 0], [63, 63], [0, 63]], dtype=np.float32)
    score_mat = np.zeros((NUM_PUCKS, NUM_PUCKS), dtype=np.float64)
    yy, xx = np.mgrid[0:64, 0:64]
    cmask = ((xx - 31.5) ** 2 + (yy - 31.5) ** 2) <= 25.0 ** 2
    rim_annulus = (((xx - 31.5) ** 2 + (yy - 31.5) ** 2) >= 19.0 ** 2) & (((xx - 31.5) ** 2 + (yy - 31.5) ** 2) <= 26.0 ** 2)
    ceramic_samples = []

    for pi, (px, py) in enumerate(puck_xy_list):
        r = PUCK_RADIUS_CM
        sq_w = np.array([
            [px - r, py + r, PUCK_HEIGHT_CM],
            [px + r, py + r, PUCK_HEIGHT_CM],
            [px + r, py - r, PUCK_HEIGHT_CM],
            [px - r, py - r, PUCK_HEIGHT_CM],
        ], dtype=np.float64)
        src_uv, _ = project_3d(K, R_cw, t_cw, sq_w)
        M_warp = cv2.getPerspectiveTransform(src_uv.astype(np.float32), dst_pts)
        patch_ink = cv2.warpPerspective(b_minus_r, M_warp, (64, 64))
        patch_bgr = cv2.warpPerspective(img_bgr, M_warp, (64, 64))
        # Sample clean neutral matte ceramic top color from outer un-inked annulus
        ann_bgr = patch_bgr[rim_annulus & (patch_ink < 8.0)]
        if len(ann_bgr) > 10:
            ceramic_samples.append(np.median(ann_bgr, axis=0))

        p_norm = np.zeros_like(patch_ink)
        vals = patch_ink[cmask]
        p_norm[cmask] = (vals - vals.mean()) / max(float(vals.std()), 1e-6)
        for di, d in enumerate(range(1, NUM_PUCKS + 1)):
            best_c = -1e9
            for dy in range(-6, 7):
                for dx in range(-6, 7):
                    shifted = np.roll(np.roll(templates[d], dy, axis=0), dx, axis=1)
                    c = float(np.mean(p_norm[cmask] * shifted[cmask]))
                    if c > best_c:
                        best_c = c
            score_mat[pi, di] = best_c

    row_ind, col_ind = linear_sum_assignment(-score_mat)
    init_pucks: dict[int, np.ndarray] = {}
    for ri, ci in zip(row_ind, col_ind):
        digit = ci + 1
        init_pucks[digit] = puck_xy_list[ri]
        print(f"  [Init Puck {digit}] xy=({puck_xy_list[ri][0]:+.2f}, {puck_xy_list[ri][1]:+.2f}) cm, match_score={score_mat[ri, ci]:.3f}")
    c_puck_bgr = np.median(np.array(ceramic_samples), axis=0).astype(np.float32)
    print(f"  [Init Ceramic] Measured blank puck top BGR = {np.round(c_puck_bgr, 1)}")
    return init_pucks, c_puck_bgr


def extract_open_terrazzo_floor(
    frame0: np.ndarray, K: np.ndarray, R_cw: np.ndarray, t_cw: np.ndarray, init_pucks: dict[int, np.ndarray]
) -> tuple[np.ndarray, np.ndarray]:
    """Rectify the open-frame terrazzo floor texture T_floor over x in [-17.5, 17.5], y in [6.5, 31.5]
    at 10 px/cm (350 x 250), plus boolean valid mask excluding the 8 initial puck footprints."""
    W_t, H_t = 350, 250
    corners_w = np.array([
        [-17.5, 31.5, 0.0],
        [ 17.5, 31.5, 0.0],
        [ 17.5,  6.5, 0.0],
        [-17.5,  6.5, 0.0],
    ], dtype=np.float64)
    src_uv, _ = project_3d(K, R_cw, t_cw, corners_w)
    dst_uv = np.array([[0, 0], [W_t - 1, 0], [W_t - 1, H_t - 1], [0, H_t - 1]], dtype=np.float32)
    M_w = cv2.getPerspectiveTransform(src_uv.astype(np.float32), dst_uv)
    t_floor = cv2.warpPerspective(frame0, M_w, (W_t, H_t), flags=cv2.INTER_LINEAR).astype(np.float32)

    # Mask out the 8 initial puck footprints + camera perspective shadow margin (r = 2.1 cm)
    valid = np.ones((H_t, W_t), dtype=bool)
    yy, xx = np.mgrid[0:H_t, 0:W_t]
    wx = -17.5 + (xx / (W_t - 1)) * 35.0
    wy = 31.5 - (yy / (H_t - 1)) * 25.0
    for xy in init_pucks.values():
        valid &= ((wx - xy[0]) ** 2 + (wy - xy[1]) ** 2) > (2.15 ** 2)
    return t_floor, valid


class CalibratedConvexCylMirror:
    """Vectorized analytic ray-cylinder intersector built purely from blind calibrated parameters."""

    def __init__(self, az_in: float, d_surf: float, s_mid: float, tilt_deg: float, kappa: float):
        self.az_in = az_in
        self.d_surf = d_surf
        self.s_mid = s_mid
        self.tilt_deg = tilt_deg
        self.kappa = kappa
        self.radius = 1.0 / kappa
        _, self.x_axis, self.y_axis, self.z_axis, self.R_lw = cylinder_frame(az_in, tilt_deg)
        Q_crest = -d_surf * self.z_axis + s_mid * self.x_axis
        self.axis_origin_w = Q_crest - self.radius * self.z_axis

    def intersect_vec(self, orig: np.ndarray, dirs: np.ndarray, t_max: np.ndarray):
        o_l = (orig - self.axis_origin_w[None, :]) @ self.R_lw.T
        d_l = dirs @ self.R_lw.T
        a = d_l[:, 0] ** 2 + d_l[:, 2] ** 2
        b = 2.0 * (o_l[:, 0] * d_l[:, 0] + o_l[:, 2] * d_l[:, 2])
        c = o_l[:, 0] ** 2 + o_l[:, 2] ** 2 - self.radius ** 2
        disc = b * b - 4.0 * a * c
        has = (a > 1e-10) & (disc >= 0.0)
        sq = np.sqrt(np.maximum(disc, 0.0))
        denom = np.where(has, 2.0 * a, 1.0)
        t1 = np.where(has, (-b - sq) / denom, 1e12)
        t2 = np.where(has, (-b + sq) / denom, 1e12)
        best_t = np.full(len(orig), 1e12, dtype=np.float64)
        best_v = np.zeros(len(orig), dtype=bool)
        best_nl = np.zeros_like(orig)
        for tc in (t1, t2):
            ok = has & (tc > 1e-2) & (tc < t_max) & (tc < best_t)
            pl = o_l + tc[:, None] * d_l
            hw = orig + tc[:, None] * dirs
            # Convex front arc (pl_z > 0), physical chamber bounds (z in [-0.3, 45], y >= -0.8, |x_l| <= 21)
            ok &= (pl[:, 2] > 0.70 * self.radius) & (np.abs(pl[:, 0]) <= 21.5)
            ok &= (hw[:, 2] >= -0.3) & (hw[:, 2] <= 45.0) & (hw[:, 1] >= -0.8) & (hw[:, 1] <= 44.5)
            nl = np.stack([pl[:, 0] / self.radius, np.zeros(len(orig)), pl[:, 2] / self.radius], axis=1)
            ok &= (np.sum(d_l * nl, axis=1) < -1e-7)
            best_t = np.where(ok, tc, best_t)
            best_nl = np.where(ok[:, None], nl, best_nl)
            best_v |= ok
        hit = orig + best_t[:, None] * dirs
        n_w = best_nl @ self.R_lw
        return best_v, best_t, hit, n_w


def track_dynamic_mirror_poses(
    frames: list[np.ndarray],
    closed_start: int,
    K: np.ndarray,
    R_cw: np.ndarray,
    t_cw: np.ndarray,
    base_mirrors: list[dict],
) -> tuple[np.ndarray, np.ndarray]:
    """Recover instantaneous (tilt_deg(t), d_surf(t)) for all 4 articulating curved mirrors
    across every closed frame from moving reflected hood-roof (z=18.2) & perimeter bowties!"""
    n_frames = len(frames)
    C_w = -R_cw.T @ t_cw
    X_all = np.vstack([np.hstack([FLOOR_FID_XY, np.zeros((len(FLOOR_FID_XY), 1))]), ROOF_FID_XYZ])
    sample_fis = sorted(set(list(range(closed_start, n_frames, 3)) + [n_frames - 1]))
    tilts_s = np.zeros((len(sample_fis), 4), dtype=np.float64)

    for si, fi in enumerate(sample_fis):
        bow = detect_bowtie_fiducials(frames[fi], v_max=305)
        for m_i, m in enumerate(base_mirrors):
            az_e = m["az_in"]
            s_e = m["s_mid"]
            kap_e = m["kappa"]
            p_h = m["p_hinge"]
            t_prev = m["tilt0"] if si == 0 else tilts_s[si - 1, m_i]

            def ds_hinge(tv: float) -> float:
                _, _, _, zt, _ = cylinder_frame(az_e, tv)
                return -float(np.dot(zt, p_h))

            def pred_uv(tv: float, ds: float, pts3: np.ndarray):
                Q_r, val = fermat_reflect_on_cylinder(C_w, pts3, az_e, ds, s_e, tv, kap_e)
                uv_r, _ = project_3d(K, R_cw, t_cw, Q_r)
                return uv_r, val

            # Warm-started small 1D scan around previous sampled tilt (+/- 0.9 deg over 3-frame step)
            best_sc, best_t = -1, t_prev
            for dt_c in np.linspace(-0.9, 0.9, 7):
                tv_c = float(t_prev + dt_c)
                uv_c, val_c = pred_uv(tv_c, ds_hinge(tv_c), X_all)
                sc = 0
                for i in range(len(X_all)):
                    if not val_c[i] or uv_c[i, 1] > 295 or uv_c[i, 1] < 8:
                        continue
                    if len(bow) > 0 and float(np.min(np.linalg.norm(bow - uv_c[i], axis=1))) < 4.5:
                        sc += 1
                if sc > best_sc:
                    best_sc, best_t = sc, tv_c

            # Two-stage tight 1-DOF floor-hinge LM fit rejecting cross-mirror outliers > 2.6 px
            cur_tv = best_t
            for thr in (4.5, 2.6):
                uv_c, val_c = pred_uv(cur_tv, ds_hinge(cur_tv), X_all)
                pw, pq = [], []
                if len(bow) > 0:
                    for i in range(len(X_all)):
                        if not val_c[i] or uv_c[i, 1] > 295 or uv_c[i, 1] < 8:
                            continue
                        j = int(np.argmin(np.linalg.norm(bow - uv_c[i], axis=1)))
                        if float(np.linalg.norm(bow[j] - uv_c[i])) < thr:
                            pw.append(X_all[i])
                            pq.append(bow[j])
                if len(pw) >= 2:
                    pw_a, pq_a = np.array(pw), np.array(pq)
                    r_opt = least_squares(
                        lambda p: (pred_uv(float(p[0]), ds_hinge(float(p[0])), pw_a)[0] - pq_a).ravel(),
                        [cur_tv],
                        bounds=([m["tilt0"] - 8.0], [m["tilt0"] + 8.0]),
                        diff_step=1e-3,
                        method="trf",
                        loss="soft_l1",
                        f_scale=0.6,
                        max_nfev=20,
                    )
                    cur_tv = float(r_opt.x[0])
            tilts_s[si, m_i] = cur_tv

    # Interpolate smooth C2 articulation trajectories onto all closed frames and recompute hinge d_surf
    tilts = np.zeros((n_frames, 4), dtype=np.float64)
    dsurfs = np.zeros((n_frames, 4), dtype=np.float64)
    all_fi = np.arange(closed_start, n_frames)
    for m_i, m in enumerate(base_mirrors):
        tilts[:closed_start, m_i] = m["tilt0"]
        t_interp = np.interp(all_fi, sample_fis, tilts_s[:, m_i])
        if len(t_interp) >= 11:
            t_interp = savgol_filter(t_interp, window_length=11, polyorder=3)
        tilts[closed_start:, m_i] = t_interp
        for fi in range(n_frames):
            _, _, _, zt, _ = cylinder_frame(m["az_in"], tilts[fi, m_i])
            dsurfs[fi, m_i] = -float(np.dot(zt, m["p_hinge"]))
    return tilts, dsurfs


def raytrace_closed_frame(
    mirrors: list[CalibratedConvexCylMirror],
    C_w: np.ndarray,
    dirs0: np.ndarray,
    u_flat: np.ndarray,
    v_flat: np.ndarray,
) -> dict[str, np.ndarray]:
    """Vectorized depth 1..3 backward curved-mirror raytracer returning rays hitting the inner arena."""
    N = len(dirs0)
    orig = np.broadcast_to(C_w, dirs0.shape).copy()
    dirs = dirs0.copy()
    active = np.ones(N, dtype=bool)
    last_m = np.full(N, -1, dtype=np.int32)

    out_u, out_v, out_d, out_fxy, out_pxy = [], [], [], [], []
    # Front shutter y = 2.5, x in [-30, 30], z in [0, 18.2]
    for depth in range(0, 4):
        idx = np.where(active)[0]
        if len(idx) == 0:
            break
        o, d, lm = orig[idx], dirs[idx], last_m[idx]
        best_t = np.full(len(idx), 1e12, dtype=np.float64)
        best_kind = np.zeros(len(idx), dtype=np.int8)  # 1=mirror, 2=occ
        best_mi = np.full(len(idx), -1, dtype=np.int32)
        best_hit = np.zeros_like(o)
        best_n = np.zeros_like(o)

        for mi, m in enumerate(mirrors):
            ok, t, hit, n = m.intersect_vec(o, d, best_t)
            ok &= (lm != mi)
            best_t = np.where(ok, t, best_t)
            best_kind = np.where(ok, 1, best_kind)
            best_mi = np.where(ok, mi, best_mi)
            best_hit = np.where(ok[:, None], hit, best_hit)
            best_n = np.where(ok[:, None], n, best_n)

        # Hood front shutter (y = 2.5, x in [-30, 30], z in [0, 18.2])
        ok_s = np.abs(d[:, 1]) > 1e-8
        ts = np.where(ok_s, (2.5 - o[:, 1]) / np.where(ok_s, d[:, 1], 1.0), 1e12)
        ps = o + ts[:, None] * d
        ok_s &= (ts > 1e-2) & (ts < best_t) & (ps[:, 0] >= -30.0) & (ps[:, 0] <= 30.0) & (ps[:, 2] >= 0.0) & (ps[:, 2] <= ROOF_Z_TOP)
        best_t = np.where(ok_s, ts, best_t)
        best_kind = np.where(ok_s, 2, best_kind)

        # Hood roof (z = 18.2, x in [-19.5, 19.5], y in [2.5, 24.0])
        ok_r = np.abs(d[:, 2]) > 1e-8
        tr = np.where(ok_r, (ROOF_Z_TOP - o[:, 2]) / np.where(ok_r, d[:, 2], 1.0), 1e12)
        pr = o + tr[:, None] * d
        ok_r &= (tr > 1e-2) & (tr < best_t) & (pr[:, 0] >= ROOF_X_MIN) & (pr[:, 0] <= ROOF_X_MAX) & (pr[:, 1] >= ROOF_Y_MIN) & (pr[:, 1] <= ROOF_Y_MAX)
        best_t = np.where(ok_r, tr, best_t)
        best_kind = np.where(ok_r, 2, best_kind)

        # Check inner arena intersection for depth >= 1
        if depth >= 1:
            down = d[:, 2] < -1e-5
            tp = np.where(down, (PUCK_HEIGHT_CM - o[:, 2]) / np.where(down, d[:, 2], -1.0), 1e12)
            tf = np.where(down, (0.0 - o[:, 2]) / np.where(down, d[:, 2], -1.0), 1e12)
            pp = o + tp[:, None] * d
            pf = o + tf[:, None] * d
            hit_a = (
                down & (tp > 1e-2) & (tp < best_t)
                & (pp[:, 0] >= -16.8) & (pp[:, 0] <= 16.8) & (pp[:, 1] >= 7.2) & (pp[:, 1] <= 30.8)
            )
            if np.any(hit_a):
                sel_i = idx[hit_a]
                out_u.append(u_flat[sel_i])
                out_v.append(v_flat[sel_i])
                out_d.append(np.full(len(sel_i), depth, dtype=np.int8))
                out_pxy.append(pp[hit_a, :2])
                out_fxy.append(pf[hit_a, :2])
                # Rays hitting the arena terminate here
                best_kind = np.where(hit_a, 3, best_kind)

        mr = best_kind == 1
        still = idx[mr]
        active[:] = False
        if len(still) > 0:
            active[still] = True
            hm, nm, dm = best_hit[mr], best_n[mr], d[mr]
            orig[still] = hm
            dirs[still] = normalize(dm - 2.0 * np.sum(dm * nm, axis=1, keepdims=True) * nm)
            last_m[still] = best_mi[mr]

    if not out_u:
        return {"u": np.zeros(0, int), "v": np.zeros(0, int), "depth": np.zeros(0, np.int8),
                "fxy": np.zeros((0, 2)), "pxy": np.zeros((0, 2))}
    return {
        "u": np.concatenate(out_u),
        "v": np.concatenate(out_v),
        "depth": np.concatenate(out_d),
        "fxy": np.vstack(out_fxy),
        "pxy": np.vstack(out_pxy),
    }


def sample_terrazzo(t_floor: np.ndarray, valid_mask: np.ndarray, fxy: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Bilinear-like lookup of rectified terrazzo texture T_floor (350x250 over [-17.5,17.5]x[6.5,31.5])."""
    H_t, W_t = t_floor.shape[:2]
    ix = np.clip(np.round((fxy[:, 0] + 17.5) / 35.0 * (W_t - 1)).astype(int), 0, W_t - 1)
    iy = np.clip(np.round((31.5 - fxy[:, 1]) / 25.0 * (H_t - 1)).astype(int), 0, H_t - 1)
    in_b = (fxy[:, 0] >= -17.3) & (fxy[:, 0] <= 17.3) & (fxy[:, 1] >= 6.7) & (fxy[:, 1] <= 31.3)
    return t_floor[iy, ix], (valid_mask[iy, ix] & in_b)


def build_floor_puck_score_map(
    frame_bgr: np.ndarray,
    rt: dict[str, np.ndarray],
    t_floor: np.ndarray,
    valid_t: np.ndarray,
    c_puck_bgr: np.ndarray,
    depth_gains: dict[int, np.ndarray],
    disk_kernel: np.ndarray,
    grid_res: float = 0.25,
) -> np.ndarray:
    """Cancel moving reflected terrazzo via dynamic curved raytracing and project puck-top
    log-likelihood onto a 0.25 cm 2D floor grid (x in [-16.5, 16.5], y in [7.5, 30.5])."""
    gw = int(round(33.0 / grid_res))  # 132
    gh = int(round(23.0 / grid_res))  # 92
    if len(rt["u"]) == 0:
        return np.zeros((gh, gw), dtype=np.float32)

    obs = frame_bgr[rt["v"], rt["u"]].astype(np.float32)  # (K, 3)
    bg_raw, bg_ok = sample_terrazzo(t_floor, valid_t, rt["fxy"])
    d_arr = rt["depth"]

    gains = np.ones((len(obs), 3), dtype=np.float32)
    for dk in (1, 2, 3):
        m_d = (d_arr == dk)
        if np.any(m_d):
            gains[m_d] = depth_gains[dk]

    pred_bg = bg_raw * gains
    pred_puck = c_puck_bgr[None, :] * gains

    err_puck = np.mean(np.abs(obs - pred_puck), axis=1)
    err_bg = np.mean(np.abs(obs - pred_bg), axis=1)

    # Strong positive evidence when pixel closely matches uniform ceramic puck top AND differs from terrazzo!
    # Strong negative evidence when pixel matches terrazzo or is way off puck color (e.g. dark shadow/fleck)!
    score_known = np.where(
        err_puck < 22.0,
        np.clip((err_bg - err_puck) / 22.0, -0.8, 2.2) + np.clip((18.0 - err_puck) / 18.0, 0.0, 0.8),
        -np.clip((err_puck - 22.0) / 35.0, 0.0, 1.4),
    )
    score_hole = np.where(err_puck < 18.0, 0.85, -0.75)
    ray_score = np.where(bg_ok, score_known, score_hole)

    d_weights = np.where(d_arr == 1, 1.0, np.where(d_arr == 2, 0.85, 0.60)).astype(np.float32)
    gx = np.clip(np.floor((rt["pxy"][:, 0] + 16.5) / grid_res).astype(int), 0, gw - 1)
    gy = np.clip(np.floor((rt["pxy"][:, 1] - 7.5) / grid_res).astype(int), 0, gh - 1)

    num = np.zeros((gh, gw), dtype=np.float32)
    den = np.zeros((gh, gw), dtype=np.float32)
    np.add.at(num, (gy, gx), ray_score * d_weights)
    np.add.at(den, (gy, gx), d_weights)
    avg = np.where(den > 1e-3, num / np.maximum(den, 1e-3), 0.0)
    # Matched-filter convolution with exact r = 1.35 cm circular puck top disk!
    resp = cv2.filter2D(avg, cv2.CV_32F, disk_kernel, borderType=cv2.BORDER_CONSTANT)
    return resp


def solve_video(video_path: Path, out_json: Path) -> dict:
    cap = cv2.VideoCapture(str(video_path))
    assert cap.isOpened(), f"Cannot open video: {video_path}"
    frames = []
    while True:
        ok, fr = cap.read()
        if not ok:
            break
        frames.append(fr)
    cap.release()
    n_frames = len(frames)
    H, W = frames[0].shape[:2]
    print(f"Loaded {n_frames} frames ({W}x{H}) from {video_path}")

    # Stage 1-3 on denoised open calibration frame (average of first 10 stationary frames)
    frame0 = np.mean(np.stack(frames[:10], axis=0).astype(np.float32), axis=0).astype(np.uint8)
    bow0 = detect_bowtie_fiducials(frame0)
    print(f"Detected {len(bow0)} bowtie fiducials on open calibration frame.")
    K, R_cw, t_cw, direct_mask = calibrate_camera_from_frame0(frame0, bow0)
    base_mirrors = discover_four_curved_mirrors(K, R_cw, t_cw, bow0[~direct_mask])
    init_pucks, c_puck_bgr = detect_and_identify_initial_pucks(frame0, K, R_cw, t_cw)
    t_floor, valid_t = extract_open_terrazzo_floor(frame0, K, R_cw, t_cw, init_pucks)

    # Auto-detect closed-hood settle frame (lower-center front shutter region stabilizes)
    ref_end = frames[-1][int(0.58 * H) : int(0.84 * H), int(0.30 * W) : int(0.70 * W)].astype(np.float32)
    closed_start = 54
    for fi in range(28, n_frames - 20):
        patch = frames[fi][int(0.58 * H) : int(0.84 * H), int(0.30 * W) : int(0.70 * W)].astype(np.float32)
        if float(np.mean(np.abs(patch - ref_end))) < 2.0:
            closed_start = fi
            break
    print(f"[Stage 4a] Detected closed-hood start at frame {closed_start}. Tracking 4 articulating curved mirrors...")

    # Stage 4a: Recover continuous dynamic articulation poses across all closed frames
    tilts, dsurfs = track_dynamic_mirror_poses(frames, closed_start, K, R_cw, t_cw, base_mirrors)
    print(
        f"[Stage 4a] Articulation tilt ranges (deg): "
        + ", ".join(f"M{i}=[{tilts[closed_start:, i].min():.2f}, {tilts[closed_start:, i].max():.2f}]" for i in range(4))
    )

    # Precompute upper-frame camera rays (stride = 2 -> fast dynamic curved raytracing)
    C_w = -R_cw.T @ t_cw
    fx = K[0, 0]
    us = np.arange(0, W, 2, dtype=np.int32)
    vs = np.arange(0, int(0.56 * H), 2, dtype=np.int32)
    uu, vv = np.meshgrid(us, vs)
    u_flat, v_flat = uu.ravel(), vv.ravel()
    dirs_c = np.stack([(u_flat - K[0, 2]) / fx, (v_flat - K[1, 2]) / fx, np.ones(len(u_flat))], axis=1)
    dirs0 = normalize(dirs_c @ R_cw)

    # Calibrate closed-hood lighting + per-bounce reflectance gain across 4 settled closed frames
    cal_fis = [
        min(closed_start + 4, n_frames - 1),
        min(closed_start + 66, n_frames - 1),
        min(closed_start + 186, n_frames - 1),
        max(closed_start + 4, n_frames - 10),
    ]
    obs_parts, bg_parts, d_parts = [], [], []
    for f_cal in sorted(set(cal_fis)):
        m_cal = [
            CalibratedConvexCylMirror(base_mirrors[i]["az_in"], dsurfs[f_cal, i], base_mirrors[i]["s_mid"], tilts[f_cal, i], base_mirrors[i]["kappa"])
            for i in range(4)
        ]
        rt_c = raytrace_closed_frame(m_cal, C_w, dirs0, u_flat, v_flat)
        if len(rt_c["u"]) == 0:
            continue
        obs_c = frames[f_cal][rt_c["v"], rt_c["u"]].astype(np.float32)
        bg_c, ok_c = sample_terrazzo(t_floor, valid_t, rt_c["fxy"])
        sel = ok_c & (np.mean(bg_c, axis=1) > 45.0)
        if np.any(sel):
            obs_parts.append(obs_c[sel])
            bg_parts.append(bg_c[sel])
            d_parts.append(rt_c["depth"][sel])
    obs_cat = np.vstack(obs_parts) if obs_parts else np.zeros((0, 3), dtype=np.float32)
    bg_cat = np.vstack(bg_parts) if bg_parts else np.zeros((0, 3), dtype=np.float32)
    d_cat = np.concatenate(d_parts) if d_parts else np.zeros(0, dtype=np.int8)
    depth_gains: dict[int, np.ndarray] = {}
    for dk in (1, 2, 3):
        sel = d_cat == dk
        if np.sum(sel) >= 40:
            ratios = obs_cat[sel] / np.maximum(bg_cat[sel], 1.0)
            depth_gains[dk] = np.median(ratios, axis=0).astype(np.float32)
        else:
            depth_gains[dk] = (depth_gains[1] * (0.91 ** (dk - 1))) if 1 in depth_gains else np.full(3, 0.91 ** dk, dtype=np.float32)
    print("[Stage 4b] Calibrated closed-hood per-depth BGR gains:", {k: np.round(v, 3).tolist() for k, v in depth_gains.items()})

    # Circular matched-filter kernel matching puck top radius 1.35 cm on 0.25 cm grid
    grid_res = 0.25
    rk = int(round(1.35 / grid_res))  # 5 cells -> 11x11 kernel
    ky, kx = np.mgrid[-rk : rk + 1, -rk : rk + 1]
    disk_kernel = ((kx * grid_res) ** 2 + (ky * grid_res) ** 2 <= 1.35 ** 2).astype(np.float32)
    disk_kernel /= float(disk_kernel.sum())

    # Stage 4b: Frame-by-frame dynamic curved raytracing + terrazzo cancellation + coupled 8-puck tracking
    state_xy = np.array([init_pucks[i] for i in range(1, NUM_PUCKS + 1)], dtype=np.float64)
    state_vel = np.zeros((NUM_PUCKS, 2), dtype=np.float64)
    history = np.zeros((n_frames, NUM_PUCKS, 2), dtype=np.float64)
    history[:closed_start] = state_xy[None, :, :]
    gh, gw = int(round(23.0 / grid_res)), int(round(33.0 / grid_res))

    for fi in range(closed_start, n_frames):
        mirrors_fi = [
            CalibratedConvexCylMirror(base_mirrors[i]["az_in"], dsurfs[fi, i], base_mirrors[i]["s_mid"], tilts[fi, i], base_mirrors[i]["kappa"])
            for i in range(4)
        ]
        rt = raytrace_closed_frame(mirrors_fi, C_w, dirs0, u_flat, v_flat)
        resp = build_floor_puck_score_map(frames[fi], rt, t_floor, valid_t, c_puck_bgr, depth_gains, disk_kernel, grid_res)

        pred_xy = state_xy + 0.80 * state_vel
        # Local continuous peak search around each predicted puck (radius 1.75 cm) with mutual exclusion
        # Order pucks by peak confidence so strongest tracks claim their disk first during tight braids!
        proposals: list[tuple[float, int, np.ndarray]] = []
        r_srch = int(round(1.75 / grid_res))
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
            # Mild kinematic prior preferring points within 1.65 cm of prediction
            score_p = patch - 0.12 * dist2
            bi = int(np.argmax(score_p))
            by, bx = divmod(bi, patch.shape[1])
            best_val = float(patch[by, bx])
            # Sub-grid quadratic centroid over 3x3 neighborhood around peak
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

        # Accept peaks greedily by confidence while enforcing physical non-overlap (>= 3.10 cm)
        proposals.sort(key=lambda item: -item[0])
        new_xy = pred_xy.copy()
        claimed: list[np.ndarray] = []
        for val, p, meas in proposals:
            if val > 0.05 and all(float(np.linalg.norm(meas - c)) >= 3.05 for c in claimed):
                new_xy[p] = 0.82 * meas + 0.18 * pred_xy[p]
                claimed.append(new_xy[p])
            else:
                # Re-search excluding already claimed puck disks (handles tight grazing braids cleanly!)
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

        state_vel = 0.55 * (new_xy - state_xy) + 0.45 * state_vel
        state_xy = new_xy
        history[fi] = state_xy

    # Final stationary window median (t = 14.15-15.00 s)
    final_xy = np.median(history[-20:], axis=0)
    ans = {
        "pucks": {
            str(i + 1): {
                "x_cm": round(float(final_xy[i, 0]), 3),
                "y_cm": round(float(final_xy[i, 1]), 3),
            }
            for i in range(NUM_PUCKS)
        }
    }
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(ans, indent=2) + "\n", encoding="utf-8")
    print(f"[Stage 5] Wrote {out_json}: {json.dumps(ans)}")
    return ans


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", type=Path, default=Path("/workspace/mirror_chamber.mp4"))
    ap.add_argument("--out", type=Path, default=Path("/workspace/answer.json"))
    args = ap.parse_args()
    solve_video(args.video, args.out)


if __name__ == "__main__":
    main()
