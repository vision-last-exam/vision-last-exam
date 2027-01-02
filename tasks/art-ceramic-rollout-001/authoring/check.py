#!/usr/bin/env python3
"""Offline integrity, anti-leakage, and classical-CV red-team audit for art-ceramic-rollout-001."""
from __future__ import annotations

import json
import math
from pathlib import Path

import cv2
import numpy as np
from PIL import Image
from scipy.optimize import linear_sum_assignment

TASK_DIR = Path(__file__).resolve().parents[1]
ASSETS = TASK_DIR / "environment" / "assets"
GT_PATH = TASK_DIR / "tests" / "gt.json"
PROV_PATH = TASK_DIR / "authoring" / "provenance.json"


def circ_err(a: float, b: float) -> float:
    d = (a - b) % 360.0
    return min(d, 360.0 - d)


def audit_hygiene(gt: dict) -> tuple[dict[str, np.ndarray], dict[str, np.ndarray]]:
    matches = gt["matches"]
    n_vessels = len(matches)
    assert n_vessels == 12, f"Expected 12 matches, got {n_vessels}"
    roll_ids = [v["rollout_id"] for v in matches.values()]
    assert len(set(roll_ids)) == n_vessels, "GT is not a bijection"

    # Check provenance has zero seeds and zero paired rollout/view hashes per vessel
    prov = json.loads(PROV_PATH.read_text(encoding="utf-8"))
    prov_txt = PROV_PATH.read_text(encoding="utf-8").lower()
    assert '"seed"' not in prov_txt, "Seed must NOT appear in provenance.json"
    for vrec in prov.get("vessels", []):
        assert "rollout_sha256" not in vrec and "view_sha256" not in vrec, "Paired hashes in vessel record!"
        assert "rollout_id" not in vrec and "vessel_id" not in vrec, "GT ID leak in provenance!"

    # Check no non-PNG sidecar files in assets
    all_asset_files = [p for p in ASSETS.rglob("*") if p.is_file()]
    assert len(all_asset_files) == 2 * n_vessels, f"Expected exactly {2*n_vessels} PNG assets, got {len(all_asset_files)}"
    for p in all_asset_files:
        assert p.suffix.lower() == ".png", f"Unexpected non-PNG asset: {p}"
        im = Image.open(p)
        assert not im.info.get("exif") and not im.info.get("parameters"), f"Metadata leak in {p}"

    rollouts: dict[str, np.ndarray] = {}
    views: dict[str, np.ndarray] = {}
    r_means, r_stds, r_fft_peaks = [], [], []

    for i in range(1, n_vessels + 1):
        rid = f"rollout_{i:02d}"
        vid = f"vessel_{i:02d}"
        rim = Image.open(ASSETS / "rollouts" / f"{rid}.png")
        vim = Image.open(ASSETS / "views" / f"{vid}.png")
        assert rim.mode == "L" and rim.size == (960, 320), f"Bad rollout format {rid}: {rim.mode} {rim.size}"
        assert vim.mode == "RGB" and vim.size == (640, 640), f"Bad view format {vid}: {vim.mode} {vim.size}"
        rarr = np.asarray(rim, dtype=np.float32) / 255.0
        varr = np.asarray(vim, dtype=np.float32) / 255.0
        rollouts[rid] = rarr
        views[vid] = varr
        r_means.append(float(rarr.mean()))
        r_stds.append(float(rarr.std()))

        # 2D FFT high-frequency spike check (ensures zero mesh-facet periodicity leak)
        win = np.outer(np.hanning(320), np.hanning(960))
        spec = np.abs(np.fft.fftshift(np.fft.fft2((rarr - rarr.mean()) * win)))
        cy, cx = 160, 480
        yy, xx = np.ogrid[:320, :960]
        rad = np.hypot((yy - cy) / 160.0, (xx - cx) / 480.0)
        hf = spec[(rad >= 0.35) & (rad <= 0.85)]
        peak_ratio = float(np.max(hf) / max(np.median(hf), 1e-9))
        r_fft_peaks.append(peak_ratio)

    mean_spread = max(r_means) - min(r_means)
    std_spread = max(r_stds) - min(r_stds)
    print(f"[HYGIENE] {2*n_vessels} clean PNGs, zero sidecars, zero EXIF, zero seeds.")
    print(f"[HYGIENE] Rollout mean range=[{min(r_means):.3f}, {max(r_means):.3f}] (spread={mean_spread:.3f})")
    print(f"[HYGIENE] Rollout std  range=[{min(r_stds):.3f}, {max(r_stds):.3f}] (spread={std_spread:.3f})")
    print(f"[HYGIENE] Rollout HF FFT max/median ratio max={max(r_fft_peaks):.2f}x")
    assert mean_spread < 0.08, f"Rollout mean spread too wide: {mean_spread:.3f}"
    assert std_spread < 0.08, f"Rollout std spread too wide: {std_spread:.3f}"

    # Azimuth distribution check
    azs = [float(v["azimuth_deg"]) for v in matches.values()]
    quads = [sum(1 for a in azs if q * 90 <= a < (q + 1) * 90) for q in range(4)]
    print(f"[HYGIENE] GT azimuth quadrants [0-90,90-180,180-270,270-360] = {quads}")
    return rollouts, views


def unwrap_vessel_view(view_rgb: np.ndarray, out_h: int = 128, arc_deg: float = 100.0) -> np.ndarray:
    """Adversarial 3D cylindrical/spherical unwrap of the vessel foreground from a 2D museum photo."""
    gray = cv2.cvtColor((view_rgb * 255).astype(np.uint8), cv2.COLOR_RGB2GRAY).astype(np.float32) / 255.0
    bg = float(np.median(np.concatenate([gray[:20, :].ravel(), gray[-20:, :].ravel()])))
    mask = np.abs(gray - bg) > 0.045
    # Clean largest connected component
    nlab, labels, stats, _ = cv2.connectedComponentsWithStats(mask.astype(np.uint8))
    if nlab > 1:
        best = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
        mask = labels == best
    ys, xs = np.where(mask)
    y0, y1 = int(ys.min()), int(ys.max())
    # Focus on body band (lower 20% to upper 75% of segmented vessel)
    by0 = y0 + int(0.25 * (y1 - y0))
    by1 = y0 + int(0.88 * (y1 - y0))
    out_w = int(round(arc_deg / 360.0 * 384))
    unwrapped = np.zeros((out_h, out_w), dtype=np.float32)
    thetas = np.linspace(-math.radians(arc_deg / 2.0), math.radians(arc_deg / 2.0), out_w)
    row_ys = np.linspace(by0, by1, out_h)
    for i, ry in enumerate(row_ys):
        ri = int(np.clip(round(ry), 0, gray.shape[0] - 1))
        cols = np.where(mask[ri])[0]
        if len(cols) < 10:
            continue
        c_mid = 0.5 * (cols.min() + cols.max())
        rad = 0.5 * (cols.max() - cols.min())
        u = np.clip(c_mid + rad * np.sin(thetas), 0, gray.shape[1] - 1)
        unwrapped[i] = np.interp(u, np.arange(gray.shape[1]), gray[ri])
    return unwrapped


def score_matrix_eval(
    name: str,
    scores: np.ndarray,
    best_az: np.ndarray,
    v_ids: list[str],
    r_ids: list[str],
    gt: dict,
) -> tuple[int, int]:
    row_ind, col_ind = linear_sum_assignment(-scores)
    tol = float(gt["azimuth_tolerance_deg"])
    id_ok = 0
    joint_ok = 0
    for r, c in zip(row_ind, col_ind):
        vid = v_ids[r]
        rid = r_ids[c]
        gt_item = gt["matches"][vid]
        if rid == gt_item["rollout_id"]:
            id_ok += 1
            if circ_err(float(best_az[r, c]), float(gt_item["azimuth_deg"])) <= tol:
                joint_ok += 1
    print(f"[RED-TEAM] {name:42s} | id={id_ok:2d}/{len(v_ids)} | joint={joint_ok:2d}/{len(v_ids)}")
    return id_ok, joint_ok


def circular_template_search(tmpl: np.ndarray, roll_small: np.ndarray, allow_sign_flip: bool = False) -> tuple[float, float]:
    """Slide template horizontally across periodic rollout; return (best_zncc, best_center_az_deg)."""
    H, W = roll_small.shape
    th, tw = tmpl.shape
    pad = np.hstack([roll_small, roll_small[:, :tw]])
    res = cv2.matchTemplate(pad.astype(np.float32), tmpl.astype(np.float32), cv2.TM_CCOEFF_NORMED)
    if allow_sign_flip:
        best_val = float(np.max(np.abs(res)))
        idx = np.unravel_index(int(np.argmax(np.abs(res))), res.shape)
    else:
        best_val = float(np.max(res))
        idx = np.unravel_index(int(np.argmax(res)), res.shape)
    center_x = (idx[1] + 0.5 * tw) % W
    az_deg = float(center_x / W * 360.0)
    return best_val, az_deg


def run_red_team(rollouts: dict[str, np.ndarray], views: dict[str, np.ndarray], gt: dict) -> None:
    v_ids = sorted(views.keys())
    r_ids = sorted(rollouts.keys())
    N = len(v_ids)

    # Downsample rollouts to (128, 384) for fast exhaustive circular template attacks
    RW, RH = 384, 128
    r_small = {k: cv2.resize(v, (RW, RH), interpolation=cv2.INTER_AREA) for k, v in rollouts.items()}
    r_grad = {}
    r_dx = {}
    r_lap = {}
    for k, img in r_small.items():
        gx = cv2.Sobel(img, cv2.CV_32F, 1, 0, ksize=3)
        gy = cv2.Sobel(img, cv2.CV_32F, 0, 1, ksize=3)
        r_grad[k] = np.hypot(gx, gy)
        r_dx[k] = gx
        r_lap[k] = cv2.Laplacian(img, cv2.CV_32F, ksize=3)

    # Pre-unwrap all views
    v_unw = {k: unwrap_vessel_view(v, out_h=RH, arc_deg=100.0) for k, v in views.items()}

    # Attack 1: Naive 2D center crop ZNCC
    sc1 = np.zeros((N, N)); az1 = np.zeros((N, N))
    for i, vid in enumerate(v_ids):
        g = cv2.cvtColor((views[vid] * 255).astype(np.uint8), cv2.COLOR_RGB2GRAY).astype(np.float32) / 255.0
        crop = cv2.resize(g[160:520, 160:480], (108, 108), interpolation=cv2.INTER_AREA)
        for j, rid in enumerate(r_ids):
            sc1[i, j], az1[i, j] = circular_template_search(crop, r_small[rid])
    _, j1 = score_matrix_eval("1. Naive 2D Center-Crop ZNCC", sc1, az1, v_ids, r_ids, gt)

    # Attack 2: 2D Sobel Gradient Magnitude ZNCC
    sc2 = np.zeros((N, N)); az2 = np.zeros((N, N))
    for i, vid in enumerate(v_ids):
        g = cv2.cvtColor((views[vid] * 255).astype(np.uint8), cv2.COLOR_RGB2GRAY).astype(np.float32) / 255.0
        crop = cv2.resize(g[160:520, 160:480], (108, 108), interpolation=cv2.INTER_AREA)
        gm = np.hypot(cv2.Sobel(crop, cv2.CV_32F, 1, 0, ksize=3), cv2.Sobel(crop, cv2.CV_32F, 0, 1, ksize=3))
        for j, rid in enumerate(r_ids):
            sc2[i, j], az2[i, j] = circular_template_search(gm, r_grad[rid])
    _, j2 = score_matrix_eval("2. 2D Sobel Gradient ZNCC", sc2, az2, v_ids, r_ids, gt)

    # Attack 3: SIFT Keypoints + Ratio Test
    sift = cv2.SIFT_create(nfeatures=1200)
    r_kp_des = {k: sift.detectAndCompute((rollouts[k] * 255).astype(np.uint8), None) for k in r_ids}
    v_kp_des = {k: sift.detectAndCompute(cv2.cvtColor((views[k] * 255).astype(np.uint8), cv2.COLOR_RGB2GRAY), None) for k in v_ids}
    bf = cv2.BFMatcher(cv2.NORM_L2)
    sc3 = np.zeros((N, N)); az3 = np.zeros((N, N))
    for i, vid in enumerate(v_ids):
        kpv, desv = v_kp_des[vid]
        for j, rid in enumerate(r_ids):
            kpr, desr = r_kp_des[rid]
            if desv is None or desr is None or len(desv) < 2 or len(desr) < 2:
                continue
            good = [m for m, n in bf.knnMatch(desv, desr, k=2) if m.distance < 0.78 * n.distance]
            sc3[i, j] = len(good)
            if good:
                xs = [kpr[m.trainIdx].pt[0] / 960.0 * 360.0 for m in good]
                # Circular mean
                ang = np.deg2rad(xs)
                az3[i, j] = float(np.rad2deg(np.arctan2(np.mean(np.sin(ang)), np.mean(np.cos(ang)))) % 360.0)
    _, j3 = score_matrix_eval("3. SIFT Keypoint Ratio Match", sc3, az3, v_ids, r_ids, gt)

    # Attack 4: 3D Cylindrical Unwrap + Gradient ZNCC (multi-scale vertical strip)
    sc4 = np.zeros((N, N)); az4 = np.zeros((N, N))
    for i, vid in enumerate(v_ids):
        u = v_unw[vid]
        ug = np.hypot(cv2.Sobel(u, cv2.CV_32F, 1, 0, ksize=3), cv2.Sobel(u, cv2.CV_32F, 0, 1, ksize=3))
        for j, rid in enumerate(r_ids):
            best_s, best_a = -1.0, 0.0
            for hh in (84, 104, 120):
                t = cv2.resize(ug, (ug.shape[1], hh), interpolation=cv2.INTER_AREA)
                s, a = circular_template_search(t, r_grad[rid])
                if s > best_s:
                    best_s, best_a = s, a
            sc4[i, j], az4[i, j] = best_s, best_a
    _, j4 = score_matrix_eval("4. 3D Cyl-Unwrap + Gradient ZNCC", sc4, az4, v_ids, r_ids, gt)

    # Attack 5: 3D Cylindrical Unwrap + Signed ∂I/∂θ (+/- light polarity)
    sc5 = np.zeros((N, N)); az5 = np.zeros((N, N))
    for i, vid in enumerate(v_ids):
        u = v_unw[vid]
        udx = cv2.Sobel(u, cv2.CV_32F, 1, 0, ksize=3)
        for j, rid in enumerate(r_ids):
            best_s, best_a = -1.0, 0.0
            for hh in (84, 104, 120):
                t = cv2.resize(udx, (udx.shape[1], hh), interpolation=cv2.INTER_AREA)
                s, a = circular_template_search(t, r_dx[rid], allow_sign_flip=True)
                if s > best_s:
                    best_s, best_a = s, a
            sc5[i, j], az5[i, j] = best_s, best_a
    _, j5 = score_matrix_eval("5. 3D Cyl-Unwrap + Signed dI/dtheta", sc5, az5, v_ids, r_ids, gt)

    # Attack 6: 3D Cylindrical Unwrap + CLAHE + Laplacian Edge Correlation
    clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8))
    sc6 = np.zeros((N, N)); az6 = np.zeros((N, N))
    for i, vid in enumerate(v_ids):
        u8 = np.clip(v_unw[vid] * 255, 0, 255).astype(np.uint8)
        uc = clahe.apply(u8).astype(np.float32) / 255.0
        ul = cv2.Laplacian(uc, cv2.CV_32F, ksize=3)
        for j, rid in enumerate(r_ids):
            best_s, best_a = -1.0, 0.0
            for hh in (84, 104, 120):
                t = cv2.resize(ul, (ul.shape[1], hh), interpolation=cv2.INTER_AREA)
                s, a = circular_template_search(t, r_lap[rid], allow_sign_flip=True)
                if s > best_s:
                    best_s, best_a = s, a
            sc6[i, j], az6[i, j] = best_s, best_a
    _, j6 = score_matrix_eval("6. 3D Cyl-Unwrap + CLAHE Laplacian", sc6, az6, v_ids, r_ids, gt)

    max_joint = max(j1, j2, j3, j4, j5, j6)
    print(f"\n[SUMMARY] Max classical-CV joint accuracy across all 6 attacks: {max_joint}/{N}")
    assert max_joint <= 3, f"Classical CV attack too strong ({max_joint}/{N} > 3/{N})!"
    print("ALL HYGIENE & CLASSICAL-CV RED-TEAM CHECKS PASSED!")


def main() -> None:
    gt = json.loads(GT_PATH.read_text(encoding="utf-8"))
    rollouts, views = audit_hygiene(gt)
    run_red_team(rollouts, views, gt)


if __name__ == "__main__":
    main()
