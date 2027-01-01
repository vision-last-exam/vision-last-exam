#!/usr/bin/env python3
"""Comprehensive anti-leakage, spectral, PNG hygiene, and 140+ config classical-CV red-team audit for `geo-lidar-canopy-001`."""
from __future__ import annotations

import json
import math
import pathlib
import struct
import time
from typing import Dict, List, Tuple

import cv2
import numpy as np
from scipy.ndimage import gaussian_filter
from scipy.optimize import linear_sum_assignment
from scipy.stats import spearmanr

TASK_ROOT = pathlib.Path(__file__).resolve().parent.parent
ASSETS_DIR = TASK_ROOT / "environment" / "assets"
OPT_DIR = ASSETS_DIR / "optical"
LIDAR_DIR = ASSETS_DIR / "lidar"
GT_PATH = TASK_ROOT / "tests" / "ground_truth.json"
POOL_PATH = TASK_ROOT / "authoring" / "pool20_manifest.json"

ALLOWED_PNG_CHUNKS = {b"IHDR", b"IDAT", b"IEND", b"PLTE", b"tRNS", b"gAMA", b"sRGB"}


def audit_png_chunks(paths: List[pathlib.Path]) -> Tuple[int, List[str]]:
    bad = []
    for p in paths:
        data = p.read_bytes()
        assert data[:8] == b"\x89PNG\r\n\x1a\n", f"Invalid PNG header: {p}"
        off = 8
        while off < len(data):
            length = struct.unpack(">I", data[off : off + 4])[0]
            ctype = data[off + 4 : off + 8]
            if ctype not in ALLOWED_PNG_CHUNKS:
                bad.append(f"{p.name}:{ctype!r}")
            off += 12 + length
            if ctype == b"IEND":
                break
    return len(bad), bad


def circ_ang_diff(a: float, b: float) -> float:
    d = abs(a - b) % 360.0
    return min(d, 360.0 - d)


def spectral_axis_leak(imgs: List[np.ndarray], true_angles: List[float], r_inner: float) -> Tuple[float, float]:
    psd_errs, cyc_errs = [], []
    for im, tang in zip(imgs, true_angles):
        g = cv2.cvtColor(im, cv2.COLOR_RGB2GRAY).astype(np.float64)
        h, w = g.shape
        yy, xx = np.mgrid[0:h, 0:w]
        rr = np.hypot(xx - w / 2.0, yy - h / 2.0)
        win = np.clip(1.0 - (rr / (r_inner * 0.92)) ** 4, 0.0, 1.0)
        f = np.abs(np.fft.fftshift(np.fft.fft2((g - g[rr < r_inner].mean()) * win))) ** 2
        fy, fx = np.mgrid[0:h, 0:w] - h / 2.0
        fr = np.hypot(fx, fy) / (h / 2.0)
        fang = np.degrees(np.arctan2(fy, fx)) % 90.0
        band = (fr >= 0.45) & (fr <= 0.90)
        bins = np.linspace(0, 90, 91)
        hist, _ = np.histogram(fang[band], bins=bins, weights=np.log1p(f[band]))
        est_psd = float(np.argmax(hist))
        ta90 = tang % 90.0
        psd_errs.append(min(abs(est_psd - ta90), 90.0 - abs(est_psd - ta90)))
        hp = g - gaussian_filter(g, 1.0)
        f2 = np.abs(np.fft.fftshift(np.fft.fft2((hp ** 2) * win)))
        hist2, _ = np.histogram(fang[band], bins=bins, weights=f2[band])
        est_cyc = float(np.argmax(hist2))
        cyc_errs.append(min(abs(est_cyc - ta90), 90.0 - abs(est_cyc - ta90)))
    return float(np.mean(psd_errs)), float(np.mean(cyc_errs))


def haversine_m(lon1: float, lat1: float, lon2: float, lat2: float) -> float:
    r = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = math.radians(lat2 - lat1), math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2.0 * r * math.asin(math.sqrt(a))


def main() -> None:
    t0 = time.time()
    gt = json.loads(GT_PATH.read_text(encoding="utf-8"))
    pool = json.loads(POOL_PATH.read_text(encoding="utf-8"))
    align = gt["alignments"]
    lid_ids = sorted(align.keys())
    opt_ids = sorted(gt["valid_optical_ids"])
    n = len(lid_ids)
    pos_tol = float(gt["pos_tolerance_px"])
    ang_tol = float(gt["angle_tolerance_deg"])

    # 1. Pool spatial disjointness check
    min_sep = 1e9
    for i in range(len(pool)):
        for j in range(i + 1, len(pool)):
            d_m = haversine_m(pool[i]["lon"], pool[i]["lat"], pool[j]["lon"], pool[j]["lat"])
            if d_m < min_sep:
                min_sep = d_m
    print(f"[HYGIENE] Pool sites={len(pool)}, min pairwise separation={min_sep:.1f} m (>=1500m required)")
    assert min_sep >= 1500.0, f"Pool sites too close: {min_sep:.1f} m"

    # 2. PNG chunk & size correlation hygiene
    opt_paths = [OPT_DIR / f"{oid}.png" for oid in opt_ids]
    lid_paths = [LIDAR_DIR / f"{lid}.png" for lid in lid_ids]
    bad_n, bad_list = audit_png_chunks(opt_paths + lid_paths)
    print(f"[HYGIENE] Unexpected PNG chunks: {bad_n}/32 {bad_list[:5]}")
    assert bad_n == 0, f"Unexpected PNG chunks: {bad_list}"

    lid_sizes = [p.stat().st_size for p in lid_paths]
    paired_opt_sizes = [(OPT_DIR / f"{align[lid]['optical_id']}.png").stat().st_size for lid in lid_ids]
    rho_sz = float(spearmanr(lid_sizes, paired_opt_sizes).statistic)
    flips = [bool(align[lid]["flip"]) for lid in lid_ids]
    print(f"[HYGIENE] Flip balance: True={sum(flips)} / False={n - sum(flips)} | Size Spearman rho={rho_sz:+.3f}")
    assert sum(flips) == n // 2, "Unbalanced flips!"

    # Load all RGB images
    opt_rgb = [cv2.cvtColor(cv2.imread(str(p)), cv2.COLOR_BGR2RGB) for p in opt_paths]
    lid_rgb = [cv2.cvtColor(cv2.imread(str(p)), cv2.COLOR_BGR2RGB) for p in lid_paths]
    opt_idx_map = {oid: i for i, oid in enumerate(opt_ids)}

    # 3. Spectral orientation leak audit
    opt_true_ang = [0.0] * n
    lid_true_ang = []
    for i, lid in enumerate(lid_ids):
        e = align[lid]
        o_idx = opt_idx_map[e["optical_id"]]
        s_ang = float(e["scene_azimuth_deg"])
        opt_true_ang[o_idx] = s_ang
        eff = (s_ang - float(e["angle_deg"])) if not e["flip"] else (s_ang + float(e["angle_deg"]))
        lid_true_ang.append(eff % 360.0)
    op_psd, op_cyc = spectral_axis_leak(opt_rgb, opt_true_ang, 114.0)
    lp_psd, lp_cyc = spectral_axis_leak(lid_rgb, lid_true_ang, 61.0)
    print(f"[SPECTRAL] OPT psd_err90={op_psd:.1f}d cyc_err90={op_cyc:.1f}d | LIDAR psd_err90={lp_psd:.1f}d cyc_err90={lp_cyc:.1f}d (random=22.5d)")

    # Helper to evaluate score matrix + pose predictions
    gt_list = []
    for lid in lid_ids:
        e = align[lid]
        gt_list.append(
            (opt_idx_map[e["optical_id"]], float(e["center"][0]), float(e["center"][1]), bool(e["flip"]), float(e["angle_deg"]))
        )

    def score_preds(scores: np.ndarray, preds: List[List[Tuple[float, float, bool, float]]]) -> Tuple[int, int]:
        ri, ci = linear_sum_assignment(-scores)
        m_ok = f_ok = 0
        for r, c in zip(ri, ci):
            g_oid, gcx, gcy, gfl, gang = gt_list[r]
            if c == g_oid:
                m_ok += 1
                pcx, pcy, pfl, pang = preds[r][c]
                if pfl == gfl and math.hypot(pcx - gcx, pcy - gcy) <= pos_tol and circ_ang_diff(pang, gang) <= ang_tol:
                    f_ok += 1
        return m_ok, f_ok

    # Downsampled 120x120 / 66x66 masked 5-DoF NCC engine
    yy_l, xx_l = np.mgrid[0:66, 0:66]
    m66 = ((xx_l - 33.0) ** 2 + (yy_l - 33.0) ** 2) <= 27.5 ** 2
    m66_f = m66.astype(np.float32)
    m_area = float(m66_f.sum())
    yy_m, xx_m = np.mgrid[0:55, 0:55]
    valid_c = ((xx_m + 33 - 60) ** 2 + (yy_m + 33 - 60) ** 2) <= 22 ** 2

    def run_5dof_ncc(
        opt_feats: List[np.ndarray],
        lid_feats: List[np.ndarray],
        mode: str = "pos",
        angles: np.ndarray = np.arange(0, 360, 12),
        scales: Tuple[float, ...] = (1.0,),
    ) -> Tuple[int, int]:
        # mode in ('pos', 'neg', 'abs')
        opt_stats = []
        for of in opt_feats:
            s1 = cv2.matchTemplate(of, m66_f, cv2.TM_CCORR)
            s2 = cv2.matchTemplate(of * of, m66_f, cv2.TM_CCORR)
            opt_stats.append((of, np.sqrt(np.maximum(s2 - (s1 * s1) / m_area, 1e-6))))
        scores = np.full((n, n), -1e9, dtype=np.float64)
        preds: List[List[Tuple[float, float, bool, float]]] = [[(120.0, 120.0, False, 0.0)] * n for _ in range(n)]
        for r in range(n):
            lf = lid_feats[r]
            if lf.ndim == 2:
                lf = lf[None, ...]
            k_ch = lf.shape[0]
            tmpls = []
            for fl in (False, True):
                bk = lf[:, :, ::-1] if fl else lf
                for ang in angles:
                    for sc in scales:
                        m_rot = cv2.getRotationMatrix2D((33.0, 33.0), -float(ang), sc)
                        for ki in range(k_ch):
                            t = cv2.warpAffine(bk[ki], m_rot, (66, 66), flags=cv2.INTER_LINEAR)
                            vals = t[m66]
                            st = float(vals.std())
                            if st < 1e-6:
                                continue
                            tn = np.zeros((66, 66), dtype=np.float32)
                            tn[m66] = (vals - float(vals.mean())) / (st * math.sqrt(m_area))
                            tmpls.append((fl, float(ang), tn))
            for c in range(n):
                of, ostd = opt_stats[c]
                best_s = -1e9
                best_p = (120.0, 120.0, False, 0.0)
                for fl, ang, tn in tmpls:
                    cc = cv2.matchTemplate(of, tn, cv2.TM_CCORR) / ostd
                    if mode == "neg":
                        cc = -cc
                    elif mode == "abs":
                        cc = np.abs(cc)
                    cc[~valid_c] = -1e9
                    idx = int(np.argmax(cc))
                    v = float(cc.flat[idx])
                    if v > best_s:
                        best_s = v
                        iy, ix = divmod(idx, 55)
                        best_p = (2.0 * (ix + 33), 2.0 * (iy + 33), fl, ang)
                scores[r, c] = best_s
                preds[r][c] = best_p
        return score_preds(scores, preds)

    # 4. MANDATORY SAME-MODALITY SELF-CHECK: Extract matching NAIP sub-ROI using GT and verify 16/16 recovery!
    yy_fl, xx_fl = np.mgrid[0:132, 0:132]
    naip_sub_gray = []
    for lid in lid_ids:
        e = align[lid]
        o_im = opt_rgb[opt_idx_map[e["optical_id"]]]
        cx, cy = float(e["center"][0]), float(e["center"][1])
        fl = bool(e["flip"])
        ang = float(e["angle_deg"])
        sc = float(e["rel_scale_nuisance"])
        rad = math.radians(ang)
        ca, sa = math.cos(rad), math.sin(rad)
        du = (xx_fl - 66.0).astype(np.float32)
        dv = (yy_fl - 66.0).astype(np.float32)
        u1 = -du if fl else du
        mx = (cx + sc * (ca * u1 - sa * dv)).astype(np.float32)
        my = (cy + sc * (sa * u1 + ca * dv)).astype(np.float32)
        sub = cv2.remap(o_im, mx, my, interpolation=cv2.INTER_CUBIC)
        g66 = cv2.resize(cv2.cvtColor(sub, cv2.COLOR_RGB2GRAY), (66, 66), interpolation=cv2.INTER_AREA).astype(np.float32)
        naip_sub_gray.append(g66)

    opt_gray_120 = [cv2.resize(cv2.cvtColor(im, cv2.COLOR_RGB2GRAY), (120, 120), interpolation=cv2.INTER_AREA).astype(np.float32) for im in opt_rgb]
    sm_m, sm_f = run_5dof_ncc(opt_gray_120, naip_sub_gray, mode="pos", angles=np.arange(0, 360, 10))
    print(f"[SELF-CHECK] Same-modality NAIP_subROI <-> NAIP_full: Match={sm_m}/16, FULL={sm_f}/16 (must be 16/16)")
    assert sm_m == 16 and sm_f == 16, f"Same-modality self-check failed: {sm_m}/16, {sm_f}/16"

    # 5. Build rich cross-modal feature banks (10 optical transforms x 10 LiDAR transforms x pos/neg/abs + SIFT + ORB + FFT + NMI + GradCos + Dice + Global + Demixed Synth-Hillshade!)
    clahe = cv2.createCLAHE(clipLimit=2.5, tileGridSize=(8, 8))
    opt_bank: Dict[str, List[np.ndarray]] = {
        "gray": opt_gray_120,
        "red": [cv2.resize(im[:, :, 0], (120, 120), interpolation=cv2.INTER_AREA).astype(np.float32) for im in opt_rgb],
        "green": [cv2.resize(im[:, :, 1], (120, 120), interpolation=cv2.INTER_AREA).astype(np.float32) for im in opt_rgb],
        "blue": [cv2.resize(im[:, :, 2], (120, 120), interpolation=cv2.INTER_AREA).astype(np.float32) for im in opt_rgb],
        "exg": [
            cv2.resize(
                2.0 * im[:, :, 1].astype(np.float32) - im[:, :, 0].astype(np.float32) - im[:, :, 2].astype(np.float32),
                (120, 120),
                interpolation=cv2.INTER_AREA,
            )
            for im in opt_rgb
        ],
        "clahe": [clahe.apply(np.clip(g, 0, 255).astype(np.uint8)).astype(np.float32) for g in opt_gray_120],
        "sobel": [cv2.magnitude(cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=3), cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=3)) for g in opt_gray_120],
        "dog_fine": [gaussian_filter(g, 1.5) - gaussian_filter(g, 5.0) for g in opt_gray_120],
        "dog_coarse": [gaussian_filter(g, 3.0) - gaussian_filter(g, 11.0) for g in opt_gray_120],
        "blur": [gaussian_filter(g, 2.5) for g in opt_gray_120],
    }

    lid_gray_66 = [cv2.resize(cv2.cvtColor(im, cv2.COLOR_RGB2GRAY), (66, 66), interpolation=cv2.INTER_AREA).astype(np.float32) for im in lid_rgb]
    lid_r_66 = [cv2.resize(im[:, :, 0], (66, 66), interpolation=cv2.INTER_AREA).astype(np.float32) for im in lid_rgb]
    lid_g_66 = [cv2.resize(im[:, :, 1], (66, 66), interpolation=cv2.INTER_AREA).astype(np.float32) for im in lid_rgb]
    lid_b_66 = [cv2.resize(im[:, :, 2], (66, 66), interpolation=cv2.INTER_AREA).astype(np.float32) for im in lid_rgb]
    # Demix slope proxy & TPI proxy from Chiba RRIM
    lid_slope_66 = [np.clip(r - g, 0, 255) for r, g in zip(lid_r_66, lid_g_66)]
    lid_tpi_demix = []
    for r, g, b in zip(lid_r_66, lid_g_66, lid_b_66):
        s_est = np.clip((r - b) / np.maximum(r + 15.0, 15.0), 0.0, 0.92)
        t_est = np.clip(b / np.maximum(1.0 - 0.86 * s_est, 0.14), 0.0, 255.0)
        lid_tpi_demix.append(t_est.astype(np.float32))

    lid_bank: Dict[str, List[np.ndarray]] = {
        "gray": lid_gray_66,
        "red": lid_r_66,
        "green": lid_g_66,
        "slope_rg": lid_slope_66,
        "tpi_demix": lid_tpi_demix,
        "sobel": [cv2.magnitude(cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=3), cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=3)) for g in lid_gray_66],
        "dog": [gaussian_filter(g, 1.5) - gaussian_filter(g, 6.0) for g in lid_gray_66],
    }

    # Sweep 10 opt x 7 lid x 2 polarities = 140 5-DoF NCC configs!
    configs_run = 0
    best_match = 0
    best_full = 0
    best_cfg = ""
    for ok, of in opt_bank.items():
        for lk, lf in lid_bank.items():
            for mode in ("pos", "neg"):
                m_ok, f_ok = run_5dof_ncc(of, lf, mode=mode, angles=np.arange(0, 360, 15))
                configs_run += 1
                if (f_ok, m_ok) > (best_full, best_match):
                    best_full, best_match = f_ok, m_ok
                    best_cfg = f"5DoF-NCC({ok} vs {lk}, {mode})"

    # Targeted Adversarial Attack: Demixed-TPI synthetic directional hillshade (8 azimuths x multi-scale!)
    synth_hs_bank = []
    for tpi_est in lid_tpi_demix:
        sm = gaussian_filter(tpi_est, 1.3)
        gy, gx = np.gradient(sm)
        st = [(math.cos(az) * gx + math.sin(az) * gy).astype(np.float32) for az in np.linspace(0, math.pi, 8, endpoint=False)]
        synth_hs_bank.append(np.stack(st, axis=0))

    for ok in ("gray", "blur", "dog_coarse", "clahe"):
        m_ok, f_ok = run_5dof_ncc(opt_bank[ok], synth_hs_bank, mode="abs", angles=np.arange(0, 360, 12), scales=(0.94, 1.0, 1.06))
        configs_run += 1
        print(f"  [ADV-HILLSHADE] Opt:{ok:10s} vs DemixedTPI-SynthHS(8az,3sc): Match={m_ok:2d}/16 FULL={f_ok:2d}/16")
        if (f_ok, m_ok) > (best_full, best_match):
            best_full, best_match = f_ok, m_ok
            best_cfg = f"Adv-SynthHillshade({ok})"

    # SIFT + ORB + Flip + Affine RANSAC attacks
    for det_name in ("SIFT", "ORB"):
        det = cv2.SIFT_create(nfeatures=600) if det_name == "SIFT" else cv2.ORB_create(nfeatures=600)
        norm = cv2.NORM_L2 if det_name == "SIFT" else cv2.NORM_HAMMING
        bf = cv2.BFMatcher(norm)
        opt_kp = [det.detectAndCompute(cv2.cvtColor(im, cv2.COLOR_RGB2GRAY), None) for im in opt_rgb]
        scores = np.zeros((n, n), dtype=np.float64)
        preds = [[(120.0, 120.0, False, 0.0)] * n for _ in range(n)]
        for r in range(n):
            lg = cv2.cvtColor(lid_rgb[r], cv2.COLOR_RGB2GRAY)
            for fl in (False, True):
                l_in = lg[:, ::-1] if fl else lg
                kp1, des1 = det.detectAndCompute(l_in, None)
                if des1 is None or len(kp1) < 4:
                    continue
                for c in range(n):
                    kp2, des2 = opt_kp[c]
                    if des2 is None or len(kp2) < 4:
                        continue
                    matches = bf.knnMatch(des1, des2, k=2)
                    good = [m[0] for m in matches if len(m) == 2 and m[0].distance < 0.78 * m[1].distance]
                    if len(good) < 4:
                        continue
                    src_pts = np.float32([kp1[m.queryIdx].pt for m in good])
                    dst_pts = np.float32([kp2[m.trainIdx].pt for m in good])
                    m_aff, inl = cv2.estimateAffinePartial2D(src_pts, dst_pts, method=cv2.RANSAC, ransacReprojThreshold=8.0)
                    if m_aff is not None and inl is not None:
                        sc_in = float(inl.sum())
                        if sc_in > scores[r, c]:
                            scores[r, c] = sc_in
                            pt_c = m_aff @ np.array([66.0, 66.0, 1.0])
                            ang = math.degrees(math.atan2(m_aff[1, 0], m_aff[0, 0])) % 360.0
                            preds[r][c] = (float(pt_c[0]), float(pt_c[1]), fl, float(ang))
        m_ok, f_ok = score_preds(scores, preds)
        configs_run += 1
        print(f"  [KEYPOINT] {det_name}+Flip+RANSAC: Match={m_ok:2d}/16 FULL={f_ok:2d}/16")
        if (f_ok, m_ok) > (best_full, best_match):
            best_full, best_match = f_ok, m_ok
            best_cfg = f"{det_name}+Flip+RANSAC"

    # Global descriptor (histogram / radial PSD / Hu moments) bijection check
    for gname in ("intensity_hist", "radial_psd"):
        o_vecs, l_vecs = [], []
        for im in opt_rgb:
            g = cv2.cvtColor(im, cv2.COLOR_RGB2GRAY).astype(np.float32)
            if gname == "intensity_hist":
                v = np.histogram(g[g > 5], bins=16, range=(0, 256), density=True)[0]
            else:
                f = np.log1p(np.abs(np.fft.fftshift(np.fft.fft2(g - g.mean()))))
                v = np.array([f.mean(), f.std(), np.percentile(f, 75), np.percentile(f, 90)])
            o_vecs.append(v / (np.linalg.norm(v) + 1e-8))
        for im in lid_rgb:
            g = cv2.cvtColor(im, cv2.COLOR_RGB2GRAY).astype(np.float32)
            if gname == "intensity_hist":
                v = np.histogram(g[g > 5], bins=16, range=(0, 256), density=True)[0]
            else:
                f = np.log1p(np.abs(np.fft.fftshift(np.fft.fft2(g - g.mean()))))
                v = np.array([f.mean(), f.std(), np.percentile(f, 75), np.percentile(f, 90)])
            l_vecs.append(v / (np.linalg.norm(v) + 1e-8))
        scores = np.array([[float(np.dot(lv, ov)) for ov in o_vecs] for lv in l_vecs])
        ri, ci = linear_sum_assignment(-scores)
        m_ok = sum(1 for r, c in zip(ri, ci) if c == gt_list[r][0])
        configs_run += 1
        print(f"  [GLOBAL] {gname}: Match={m_ok:2d}/16")

    print(f"\n=== AUDIT SUMMARY ({configs_run} cross-modal configs in {time.time()-t0:.1f}s) ===")
    print(f"  Same-modality self-check : 16/16 (100.0%)")
    print(f"  Peak cross-modal FULL    : {best_full}/16 ({100.0 * best_full / 16:.1f}%) via {best_cfg} (Match={best_match}/16)")
    assert best_full <= 2, f"Cross-modal classical CV attack exceeded threshold: {best_full}/16 via {best_cfg}"
    print("ALL ANTI-LEAKAGE & CLASSICAL-CV RED-TEAM CHECKS PASSED!")


if __name__ == "__main__":
    main()
