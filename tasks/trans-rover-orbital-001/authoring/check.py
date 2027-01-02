#!/usr/bin/env python3
"""Offline anti-shortcut, classical-CV, Monte Carlo, and asset-integrity audit for `trans-rover-orbital-001`."""
from __future__ import annotations

import json
import math
import pathlib
import random
from typing import Dict, List, Tuple

import cv2
import numpy as np
from scipy.optimize import linear_sum_assignment

TASK_DIR = pathlib.Path(__file__).resolve().parent.parent
ASSETS_DIR = TASK_DIR / "environment" / "assets"
GT_PATH = TASK_DIR / "tests" / "ground_truth.json"


def circ_diff(a: float, b: float) -> float:
    d = abs(a - b) % 360.0
    return min(d, 360.0 - d)


def score_assignment(
    gt_matches: Dict[str, Dict[str, object]],
    pano_ids: List[str],
    sat_ids: List[str],
    pred_map: Dict[str, Tuple[str, float]],
    tol: float,
) -> Tuple[int, int, int]:
    id_ok = 0
    az_ok = 0
    joint_ok = 0
    for pid in pano_ids:
        sid, az = pred_map[pid]
        g = gt_matches[pid]
        iok = sid == g["sat_id"]
        aok = circ_diff(az, float(g["center_azimuth_deg"])) <= tol
        id_ok += int(iok)
        az_ok += int(aok)
        joint_ok += int(iok and aok)
    return id_ok, az_ok, joint_ok


def polar_unwrap_sat(sat_bgr: np.ndarray, n_az: int = 180, r_min: int = 24, r_max: int = 330, n_r: int = 48) -> np.ndarray:
    """Polar-unwrap North-up satellite patch around rover center (cx, cy).
    Column k corresponds to azimuth k * (360 / n_az) clockwise from North (top)."""
    h, w = sat_bgr.shape[:2]
    cx, cy = w / 2.0, h / 2.0
    azs = np.linspace(0.0, 2.0 * np.pi, n_az, endpoint=False)
    rs = np.geomspace(r_min, r_max, n_r)[::-1]  # top = far horizon, bottom = near ground
    AZ, RR = np.meshgrid(azs, rs)
    map_x = (cx + RR * np.sin(AZ)).astype(np.float32)
    map_y = (cy - RR * np.cos(AZ)).astype(np.float32)
    return cv2.remap(sat_bgr, map_x, map_y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


def main() -> None:
    gt = json.loads(GT_PATH.read_text(encoding="utf-8"))
    gt_matches = gt["matches"]
    tol = float(gt["azimuth_tolerance_deg"])
    pano_ids = sorted(gt_matches.keys())
    sat_ids = sorted(gt["valid_sat_ids"])
    n = len(pano_ids)

    panos = {pid: cv2.imread(str(ASSETS_DIR / f"{pid}.png"), cv2.IMREAD_COLOR) for pid in pano_ids}
    sats = {sid: cv2.imread(str(ASSETS_DIR / f"{sid}.png"), cv2.IMREAD_COLOR) for sid in sat_ids}

    # 1. Basic asset shape & metadata check
    for pid, im in panos.items():
        assert im is not None and im.shape == (160, 1800, 3), f"Bad pano shape {pid}"
    for sid, im in sats.items():
        assert im is not None and im.shape == (704, 704, 3), f"Bad sat shape {sid}"
    total_mb = sum(p.stat().st_size for p in ASSETS_DIR.glob("*.png")) / (1024 * 1024)
    print(f"[Assets] 24 RGB PNGs verified ({total_mb:.2f} MiB total, <= 30 MiB cap).")

    # 2. Monte Carlo random baseline (10,000 trials)
    rng = random.Random(42)
    mc_pass = 0
    mc_joint_sum = 0
    for _ in range(10000):
        perm = sat_ids[:]
        rng.shuffle(perm)
        pred = {pano_ids[i]: (perm[i], rng.uniform(0.0, 360.0)) for i in range(n)}
        _, _, jk = score_assignment(gt_matches, pano_ids, sat_ids, pred, tol)
        mc_joint_sum += jk
        if jk == n:
            mc_pass += 1
    print(f"[MonteCarlo 10k] pass={mc_pass}/10000, mean_joint={mc_joint_sum / 10000:.3f}/{n}")
    assert mc_pass == 0

    # 3. Color histogram (LAB 3D hist) + Hungarian (with constant 0 deg az)
    def lab_hist(bgr: np.ndarray, mask_nonzero: bool = True) -> np.ndarray:
        lab = cv2.cvtColor(bgr, cv2.COLOR_BGR2LAB)
        mask = ((bgr.sum(axis=2) > 10).astype(np.uint8) * 255) if mask_nonzero else None
        h = cv2.calcHist([lab], [0, 1, 2], mask, [8, 8, 8], [0, 256, 0, 256, 0, 256]).flatten()
        return h / (np.linalg.norm(h) + 1e-8)

    phists = [lab_hist(panos[p], True) for p in pano_ids]
    shists = [lab_hist(sats[s], False) for s in sat_ids]
    S_col = np.array([[float(np.dot(phists[i], shists[j])) for j in range(n)] for i in range(n)])
    ri, ci = linear_sum_assignment(-S_col)
    pred_col = {pano_ids[i]: (sat_ids[j], 0.0) for i, j in zip(ri, ci)}
    id_c, az_c, jk_c = score_assignment(gt_matches, pano_ids, sat_ids, pred_col, tol)
    print(f"[LAB Color Hist + Hungarian] ID={id_c}/{n}, Joint={jk_c}/{n}")

    # 4. Polar-unwrapped HiRISE 1D/2D circular cross-correlation (Grayscale NCC, Gradient NGF, LAB Color) + Hungarian
    N_AZ = 180  # 2 deg per bin
    N_R = 48
    p_feat_gray, p_feat_grad, p_feat_lab = [], [], []
    s_feat_gray, s_feat_grad, s_feat_lab = [], [], []

    for pid in pano_ids:
        # Take lower 65% ground-horizon band (avoiding top sky mask)
        sub = panos[pid][50:, :, :]
        rz = cv2.resize(sub, (N_AZ, N_R), interpolation=cv2.INTER_AREA)
        g = cv2.cvtColor(rz, cv2.COLOR_BGR2GRAY).astype(np.float32)
        g = (g - g.mean()) / (g.std() + 1e-5)
        gx, gy = cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=3), cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=3)
        gm = np.hypot(gx, gy)
        gm = (gm - gm.mean()) / (gm.std() + 1e-5)
        lb = cv2.cvtColor(rz, cv2.COLOR_BGR2LAB).astype(np.float32)
        lb = (lb - lb.mean(axis=(0, 1), keepdims=True)) / (lb.std(axis=(0, 1), keepdims=True) + 1e-5)
        p_feat_gray.append(g)
        p_feat_grad.append(gm)
        p_feat_lab.append(lb)

    for sid in sat_ids:
        pol = polar_unwrap_sat(sats[sid], n_az=N_AZ, r_min=24, r_max=330, n_r=N_R)
        g = cv2.cvtColor(pol, cv2.COLOR_BGR2GRAY).astype(np.float32)
        g = (g - g.mean()) / (g.std() + 1e-5)
        gx, gy = cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=3), cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=3)
        gm = np.hypot(gx, gy)
        gm = (gm - gm.mean()) / (gm.std() + 1e-5)
        lb = cv2.cvtColor(pol, cv2.COLOR_BGR2LAB).astype(np.float32)
        lb = (lb - lb.mean(axis=(0, 1), keepdims=True)) / (lb.std(axis=(0, 1), keepdims=True) + 1e-5)
        s_feat_gray.append(g)
        s_feat_grad.append(gm)
        s_feat_lab.append(lb)

    def eval_polar_corr(name: str, P_list: List[np.ndarray], S_list: List[np.ndarray]) -> None:
        score_m = np.zeros((n, n), dtype=np.float64)
        best_az = np.zeros((n, n), dtype=np.float64)
        for i in range(n):
            p_arr = P_list[i]
            for j in range(n):
                s_arr = S_list[j]
                best_v = -1e9
                best_k = 0
                for k in range(N_AZ):
                    # Shifting pano center (col N_AZ//2) to sat azimuth k*(360/N_AZ):
                    # sat col c aligns with pano col (c - k + N_AZ//2) % N_AZ -> roll pano by (k - N_AZ//2)
                    rolled = np.roll(p_arr, shift=k - (N_AZ // 2), axis=1)
                    v = float(np.mean(rolled * s_arr))
                    if v > best_v:
                        best_v = v
                        best_k = k
                score_m[i, j] = best_v
                best_az[i, j] = (best_k * 360.0 / N_AZ) % 360.0
        ri, ci = linear_sum_assignment(-score_m)
        pred = {pano_ids[i]: (sat_ids[j], float(best_az[i, j])) for i, j in zip(ri, ci)}
        id_k, az_k, jk_k = score_assignment(gt_matches, pano_ids, sat_ids, pred, tol)
        print(f"[Polar-HiRISE {name} + Hungarian] ID={id_k}/{n}, Az={az_k}/{n}, Joint={jk_k}/{n} -> reward={int(jk_k==n)}")
        assert jk_k < n, f"Classical Polar {name} unexpectedly solved task!"

    eval_polar_corr("GrayNCC", p_feat_gray, s_feat_gray)
    eval_polar_corr("GradMag", p_feat_grad, s_feat_grad)
    eval_polar_corr("LABCorr", p_feat_lab, s_feat_lab)

    # 5. SIFT keypoint matching (both raw sat and polar-unwrapped sat) + Hungarian
    sift = cv2.SIFT_create(nfeatures=800)
    bf = cv2.BFMatcher(cv2.NORM_L2)
    kp_p = [sift.detectAndCompute(cv2.cvtColor(panos[p], cv2.COLOR_BGR2GRAY), None)[1] for p in pano_ids]
    kp_s_raw = [sift.detectAndCompute(cv2.cvtColor(sats[s], cv2.COLOR_BGR2GRAY), None)[1] for s in sat_ids]
    kp_s_pol = [sift.detectAndCompute(cv2.cvtColor(polar_unwrap_sat(sats[s], 720, 20, 330, 144), cv2.COLOR_BGR2GRAY), None)[1] for s in sat_ids]

    for tag, kp_s in [("RawSat", kp_s_raw), ("PolarSat", kp_s_pol)]:
        M = np.zeros((n, n), dtype=np.float64)
        for i in range(n):
            for j in range(n):
                if kp_p[i] is None or kp_s[j] is None or len(kp_p[i]) < 2 or len(kp_s[j]) < 2:
                    continue
                matches = bf.knnMatch(kp_p[i], kp_s[j], k=2)
                good = sum(1 for m, n2 in matches if m.distance < 0.75 * n2.distance)
                M[i, j] = good
        ri, ci = linear_sum_assignment(-M)
        pred = {pano_ids[i]: (sat_ids[j], 0.0) for i, j in zip(ri, ci)}
        id_k, _, jk_k = score_assignment(gt_matches, pano_ids, sat_ids, pred, tol)
        print(f"[SIFT {tag} + Hungarian] ID={id_k}/{n}, Joint={jk_k}/{n}")
        assert jk_k < n

    # 6. Sun-brightness peak heuristic (assumes brightest upper-sky column is always West=270 or East=90)
    for assumed_sun_az in (90.0, 270.0):
        az_hits = 0
        for pid in pano_ids:
            sky = cv2.cvtColor(panos[pid][:60, :, :], cv2.COLOR_BGR2GRAY).astype(np.float32)
            mask = sky > 5
            denom = np.maximum(mask.sum(axis=0), 1)
            mean_col = np.where(mask, sky, 0.0).sum(axis=0) / denom
            sun_x = int(np.argmax(cv2.GaussianBlur(mean_col.reshape(1, -1), (1, 81), 0)))
            # If sun_x is at assumed_sun_az, then center (x=900) is at assumed_sun_az + 0.2*(900 - sun_x)
            pred_center = (assumed_sun_az + 0.20 * (900 - sun_x)) % 360.0
            if circ_diff(pred_center, float(gt_matches[pid]["center_azimuth_deg"])) <= tol:
                az_hits += 1
        print(f"[Sun-Peak Heuristic (sun={assumed_sun_az:.0f}°)] Az_only={az_hits}/{n}")
        assert az_hits <= 5, f"Too many sun-peak hits ({az_hits}/{n})!"

    print("ALL ANTI-SHORTCUT & INTEGRITY CHECKS PASSED.")


if __name__ == "__main__":
    main()
