#!/usr/bin/env python3
"""
Standalone offline classical CV + solar-physics PFSS extrapolation + full-circle masked bandpass
FFT + Oracle-Supervised 24-feature Virtual-Corona Ridge Regression + keypoint + whitened + NMI +
gradient/morphology + forensic spectral verification directly on the ACTUAL built PNG assets
in `tasks/phys-solar-magnetocorona-001/environment/assets/{hmi,aia}/`.

Includes mandatory same-modality `HMI_subROI <-> HMI_full` self-check (must hit 100% N/N) using
the exact Flip-First-Then-CW-Rotate convention from `instruction.md`.
"""
from __future__ import annotations

import argparse
import json
import math
import pathlib
import time
from concurrent.futures import ThreadPoolExecutor

import cv2
import numpy as np
from scipy.ndimage import gaussian_filter, uniform_filter
from scipy.optimize import linear_sum_assignment

TASK_DIR = pathlib.Path(__file__).resolve().parent.parent


def ang_diff(a: float, b: float) -> float:
    d = abs(a - b) % 360.0
    return min(d, 360.0 - d)


def bpass(x: np.ndarray, s1: float, s2: float) -> np.ndarray:
    return cv2.GaussianBlur(x.astype(np.float32), (0, 0), s1) - cv2.GaussianBlur(x.astype(np.float32), (0, 0), s2)


def decode_bz(hmi_bgr: np.ndarray) -> np.ndarray:
    """Recover signed normalized B_z in [-1, 1] directly from diverging blue/gray/red HMI PNG."""
    r = hmi_bgr[..., 2].astype(np.float32)
    b = hmi_bgr[..., 0].astype(np.float32)
    return (r - b) / 255.0


def decode_aia_scalar(aia_bgr: np.ndarray) -> np.ndarray:
    """Recover monotonic scalar EUV brightness from inferno-colormapped AIA PNG."""
    # Inferno luminance monotonically increases from dark purple -> orange -> bright yellow
    return (0.299 * aia_bgr[..., 2] + 0.587 * aia_bgr[..., 1] + 0.114 * aia_bgr[..., 0]).astype(np.float32)


def compute_pfss_fields(bz: np.ndarray, heights=(3.0, 8.0, 16.0)) -> dict[str, np.ndarray]:
    H, W = bz.shape
    ky = 2.0 * math.pi * np.fft.fftfreq(H)
    kx = 2.0 * math.pi * np.fft.fftfreq(W)
    KX, KY = np.meshgrid(kx, ky)
    K = np.hypot(KX, KY)
    Ksafe = np.where(K > 1e-6, K, 1.0)
    F = np.fft.fft2(bz.astype(np.float32))
    out = {}
    for z in heights:
        att = np.exp(-K * z)
        bx = np.real(np.fft.ifft2(1j * (KX / Ksafe) * att * F)).astype(np.float32)
        by = np.real(np.fft.ifft2(1j * (KY / Ksafe) * att * F)).astype(np.float32)
        bzz = np.real(np.fft.ifft2(att * F)).astype(np.float32)
        bh = np.hypot(bx, by)
        out[f"pfss_bh_z{int(z)}"] = bh
        out[f"pfss_btot_z{int(z)}"] = np.hypot(bh, bzz)
        out[f"pfss_absbz_z{int(z)}"] = np.abs(bzz)
    return out


def extract_hmi_features(bgr_u8: np.ndarray, mask: np.ndarray) -> dict[str, np.ndarray]:
    bz = decode_bz(bgr_u8)
    ab = np.abs(bz)
    bp = np.maximum(0.0, bz)
    bn = np.maximum(0.0, -bz)
    plage = ab * np.exp(-((ab - 0.35) / 0.25) ** 2)
    ring_moss = gaussian_filter(ab, 2.5) * np.exp(-((ab - 0.30) / 0.28) ** 2)
    umbra = (ab > 0.72).astype(np.float32)
    pil4 = gaussian_filter(bp, 4.0) * gaussian_filter(bn, 4.0)
    pil10 = gaussian_filter(bp, 10.0) * gaussian_filter(bn, 10.0)
    gx = cv2.Sobel(bz, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(bz, cv2.CV_32F, 0, 1, ksize=3)
    sob = gaussian_filter(np.hypot(gx, gy), 2.5)
    m5 = uniform_filter(ab, 9)
    std5 = np.sqrt(np.maximum(0.0, uniform_filter(ab * ab, 9) - m5 * m5))
    m11 = uniform_filter(ab, 19)
    std11 = np.sqrt(np.maximum(0.0, uniform_filter(ab * ab, 19) - m11 * m11))
    dog = gaussian_filter(ab, 2.0) - gaussian_filter(ab, 8.0)
    fs = gaussian_filter(ab, 2.0)
    fxx = cv2.Sobel(fs, cv2.CV_32F, 2, 0, ksize=3)
    fyy = cv2.Sobel(fs, cv2.CV_32F, 0, 2, ksize=3)
    fxy = cv2.Sobel(fs, cv2.CV_32F, 1, 1, ksize=3)
    tr = fxx + fyy
    det = np.sqrt(np.maximum(0.0, (fxx - fyy) ** 2 + 4.0 * fxy ** 2))
    hess = gaussian_filter(np.maximum(np.abs(0.5 * (tr + det)), np.abs(0.5 * (tr - det))), 2.5)
    pfss = compute_pfss_fields(bz, heights=(3.0, 8.0, 16.0))
    return {
        "hmi_absB": ab,
        "hmi_sqrtB": np.sqrt(ab + 1e-4),
        "hmi_B2": ab * ab,
        "hmi_plage": plage,
        "hmi_ringmoss": ring_moss,
        "hmi_umbra": gaussian_filter(umbra, 2.0),
        "hmi_pil4": pil4,
        "hmi_pil10": pil10,
        "hmi_sobel": sob,
        "hmi_std5": std5,
        "hmi_std11": std11,
        "hmi_dog": dog,
        "hmi_hess": hess,
        "hmi_pfss_bh3": pfss["pfss_bh_z3"],
        "hmi_pfss_bh8": pfss["pfss_bh_z8"],
        "hmi_pfss_bh16": pfss["pfss_bh_z16"],
        "hmi_pfss_btot8": pfss["pfss_btot_z8"],
        "hmi_bz": bz,
    }


def extract_aia_features(bgr_u8: np.ndarray) -> dict[str, np.ndarray]:
    sc = decode_aia_scalar(bgr_u8)
    gx = cv2.Sobel(sc, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(sc, cv2.CV_32F, 0, 1, ksize=3)
    sob = gaussian_filter(np.hypot(gx, gy), 2.5)
    return {
        "aia_raw": sc,
        "aia_pow034": (sc + 1.0) ** 0.34,
        "aia_dog": gaussian_filter(sc, 2.0) - gaussian_filter(sc, 8.0),
        "aia_sobel": sob,
    }


def whiten_img(im: np.ndarray, eps: float = 1e-2) -> np.ndarray:
    f = im.astype(np.float32) - float(im.mean())
    F = np.fft.fft2(f)
    mag = np.abs(F)
    return np.real(np.fft.ifft2(F / (mag + eps * float(mag.mean() + 1e-6)))).astype(np.float32)


def build_tpl_bank_flip_first(
    roi_maps: list[np.ndarray],
    roi_sz: int,
    hmi_sz: int,
    r_hmi_arc: float,
    r_roi_arc: float,
    E_SZ: int,
    ang_step: float = 10.0,
    scales=(0.86, 0.95, 1.05, 1.15),
):
    scale_fac = E_SZ / float(hmi_sz)
    rc = (roi_sz - 1) / 2.0
    angs = np.arange(0.0, 360.0, ang_step)
    base_diam = 2.0 * (hmi_sz * 0.458) * (r_roi_arc / r_hmi_arc) * scale_fac
    sq_side0 = base_diam / math.sqrt(2.0)
    hs_src = int(round(roi_sz * 0.448 / math.sqrt(2.0)))
    ci = roi_sz // 2
    tpls = []
    for raw0 in roi_maps:
        raw = raw0.astype(np.float32)
        arr = []
        for fl_i in (0, 1):
            base = cv2.flip(raw, 1) if fl_i else raw
            for ang in angs:
                Mat = cv2.getRotationMatrix2D((rc, rc), -ang, 1.0)
                rot = cv2.warpAffine(base, Mat, (roi_sz, roi_sz), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
                sq = rot[ci - hs_src:ci + hs_src, ci - hs_src:ci + hs_src]
                for sc in scales:
                    ts = max(14, int(round(sq_side0 * sc)))
                    arr.append((cv2.resize(sq, (ts, ts), interpolation=cv2.INTER_AREA).astype(np.float32), fl_i, ang, ts))
        tpls.append(arr)
    return tpls, scale_fac


def score_matrix(S, best_info, gt_list, pos_tol, ang_tol):
    ri, ci = linear_sum_assignment(-S)
    id_ok = pos_ok = full_ok = oracle_full = 0
    for s_i, e_p in zip(ri, ci):
        g = gt_list[s_i]
        e_t = g["hmi_idx"]
        if e_p == e_t:
            id_ok += 1
            inf = best_info[s_i][e_p]
            if inf is not None:
                fl_p, ang_p, cx_p, cy_p = inf
                if math.hypot(cx_p - g["cx"], cy_p - g["cy"]) <= pos_tol:
                    pos_ok += 1
                    if fl_p == int(g["flip"]) and ang_diff(ang_p, g["angle_deg"]) <= ang_tol:
                        full_ok += 1
        inf_o = best_info[s_i][e_t]
        if inf_o is not None:
            fl_o, ang_o, cx_o, cy_o = inf_o
            if math.hypot(cx_o - g["cx"], cy_o - g["cy"]) <= pos_tol and fl_o == int(g["flip"]) and ang_diff(ang_o, g["angle_deg"]) <= ang_tol:
                oracle_full += 1
    return full_ok, pos_ok, id_ok, oracle_full


def run_tm(hmi_ds, tpls, sf, gt_list, pos_tol, ang_tol, negate=False, keep_topk=0, workers=8):
    N = len(hmi_ds)
    S = np.full((N, N), -1e9, np.float32)
    best_info = [[None] * N for _ in range(N)]
    topk = [[[] for _ in range(N)] for _ in range(N)] if keep_topk > 0 else None

    def row_fn(s_i):
        rs = np.full(N, -1e9, np.float32)
        ri = [None] * N
        rtk = [[] for _ in range(N)] if keep_topk > 0 else None
        for e_i in range(N):
            him = hmi_ds[e_i]
            b_sc, b_inf = -1e9, None
            cands = []
            for tpl, fl_i, ang, ts in tpls[s_i]:
                res = cv2.matchTemplate(him, tpl, cv2.TM_CCOEFF_NORMED)
                if negate:
                    minv, _, minl, _ = cv2.minMaxLoc(res)
                    mv, ml = -minv, minl
                else:
                    _, mv, _, ml = cv2.minMaxLoc(res)
                if mv > b_sc:
                    b_sc = mv
                    b_inf = (fl_i, ang, (ml[0] + ts / 2.0) / sf, (ml[1] + ts / 2.0) / sf)
                if keep_topk > 0:
                    cands.append((mv, fl_i, ang, ml[0], ml[1], ts, tpl))
            rs[e_i] = b_sc
            ri[e_i] = b_inf
            if keep_topk > 0:
                cands.sort(key=lambda x: x[0], reverse=True)
                rtk[e_i] = cands[:keep_topk]
        return s_i, rs, ri, rtk

    with ThreadPoolExecutor(max_workers=workers) as ex:
        for s_i, rs, ri, rtk in ex.map(row_fn, range(N)):
            S[s_i] = rs
            best_info[s_i] = ri
            if keep_topk > 0:
                topk[s_i] = rtk
    return score_matrix(S, best_info, gt_list, pos_tol, ang_tol), topk


def run_full_circle_masked(
    H_maps: list[np.ndarray],
    M_maps: list[np.ndarray],
    mask_h: np.ndarray,
    hmi_sz: int,
    roi_sz: int,
    gt_list,
    pos_tol: float,
    ang_tol: float,
    ang_step: float = 3.0,
    scales=(0.88, 0.925, 0.97, 1.015, 1.06, 1.11, 1.16),
    E_SZ: int = 112,
    workers: int = 8,
):
    """Full-circle masked NCC across 100% of circular disc area at fine 3-deg x 7-scale (returns raw + row/col Z)."""
    N = len(H_maps)
    sf = E_SZ / float(hmi_sz)
    cr = (roi_sz - 1) / 2.0
    H_ds = [cv2.resize(h.astype(np.float32), (E_SZ, E_SZ), interpolation=cv2.INTER_AREA) for h in H_maps]
    H_m = (cv2.resize(mask_h.astype(np.float32), (E_SZ, E_SZ), interpolation=cv2.INTER_AREA) > 0.95).astype(np.float32)
    angs = np.arange(0.0, 360.0, ang_step)
    base_sz = int(round(roi_sz * (64.0 / 128.0) * (hmi_sz / float(roi_sz)) * sf))

    tpls = []
    for m_im in M_maps:
        arr = []
        for fl_i in (0, 1):
            base = cv2.flip(m_im.astype(np.float32), 1) if fl_i else m_im.astype(np.float32)
            for ang in angs:
                Mat = cv2.getRotationMatrix2D((cr, cr), -ang, 1.0)
                rot = cv2.warpAffine(base, Mat, (roi_sz, roi_sz), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
                for sc in scales:
                    ts = max(16, int(round(base_sz * sc)))
                    if ts % 2 == 1:
                        ts += 1
                    tr_ = cv2.resize(rot, (ts, ts), interpolation=cv2.INTER_AREA)
                    yy, xx = np.mgrid[:ts, :ts]
                    c = (ts - 1) / 2.0
                    cm = (np.hypot(yy - c, xx - c) <= ts * 0.445).astype(np.float32)
                    vals = tr_[cm > 0.5]
                    if vals.std() < 1e-5:
                        continue
                    tz = ((tr_ - vals.mean()) / (vals.std() * math.sqrt(len(vals)))) * cm
                    arr.append((tz.astype(np.float32), fl_i, ang, ts))
        tpls.append(arr)

    ts_set = sorted({x[3] for x in tpls[0]})
    H_den = {}
    for e_i in range(N):
        him = H_ds[e_i]
        h2 = him * him
        for ts in ts_set:
            yy, xx = np.mgrid[:ts, :ts]
            c = (ts - 1) / 2.0
            cm = (np.hypot(yy - c, xx - c) <= ts * 0.445).astype(np.float32)
            cnt = float(cm.sum())
            valid = cv2.matchTemplate(H_m, cm, cv2.TM_CCORR) >= (cnt - 1.5)
            s1 = cv2.matchTemplate(him, cm, cv2.TM_CCORR)
            s2 = cv2.matchTemplate(h2, cm, cv2.TM_CCORR)
            H_den[(e_i, ts)] = np.where(valid, 1.0 / np.sqrt(np.maximum(1e-6, s2 - s1 * s1 / cnt)), 0.0).astype(np.float32)

    S = np.full((N, N), -1e9, np.float32)
    best_inf = [[None] * N for _ in range(N)]

    def row_fn(s_i):
        rs = np.full(N, -1e9, np.float32)
        ri = [None] * N
        for e_i in range(N):
            him = H_ds[e_i]
            br, bir = -1e9, None
            for tz, fl_i, ang, ts in tpls[s_i]:
                _, mv, _, ml = cv2.minMaxLoc(cv2.matchTemplate(him, tz, cv2.TM_CCORR) * H_den[(e_i, ts)])
                if mv > br:
                    br = mv
                    bir = (fl_i, ang, (ml[0] + ts / 2.0) / sf, (ml[1] + ts / 2.0) / sf)
            rs[e_i] = br
            ri[e_i] = bir
        return s_i, rs, ri

    with ThreadPoolExecutor(max_workers=workers) as ex:
        for s_i, rs, ri in ex.map(row_fn, range(N)):
            S[s_i] = rs
            best_inf[s_i] = ri

    raw_sc = score_matrix(S, best_inf, gt_list, pos_tol, ang_tol)
    Sz = (S - S.mean(1, keepdims=True)) / (S.std(1, keepdims=True) + 1e-6) + (
        S - S.mean(0, keepdims=True)
    ) / (S.std(0, keepdims=True) + 1e-6)
    z_sc = score_matrix(Sz, best_inf, gt_list, pos_tol, ang_tol)
    return raw_sc, z_sc


def run_rerank(hmi_ds, topk, sf, gt_list, pos_tol, ang_tol, mode="nmi"):
    N = len(hmi_ds)
    S = np.full((N, N), -1e9, np.float32)
    best_info = [[None] * N for _ in range(N)]
    for s_i in range(N):
        for e_i in range(N):
            him = hmi_ds[e_i]
            b_sc, b_inf = -1e9, None
            for _, fl_i, ang, x0, y0, ts, tpl in topk[s_i][e_i]:
                patch = him[y0:y0 + ts, x0:x0 + ts]
                if patch.shape != tpl.shape:
                    continue
                if mode == "nmi":
                    ev, tv = patch.ravel(), tpl.ravel()
                    elo, ehi = np.percentile(ev, [2, 98]); tlo, thi = np.percentile(tv, [2, 98])
                    eq = np.clip(((ev - elo) / max(1e-5, ehi - elo) * 15).astype(np.int32), 0, 15)
                    tq = np.clip(((tv - tlo) / max(1e-5, thi - tlo) * 15).astype(np.int32), 0, 15)
                    M = float(len(eq))
                    pe = np.bincount(eq, minlength=16) / M
                    pt = np.bincount(tq, minlength=16) / M
                    jt = np.bincount(eq * 16 + tq, minlength=256) / M
                    he = -np.sum(pe[pe > 0] * np.log(pe[pe > 0]))
                    ht = -np.sum(pt[pt > 0] * np.log(pt[pt > 0]))
                    hj = -np.sum(jt[jt > 0] * np.log(jt[jt > 0]))
                    sc = float((he + ht) / max(1e-6, hj))
                elif mode == "gradcos":
                    egx = cv2.Sobel(patch, cv2.CV_32F, 1, 0, ksize=3)
                    egy = cv2.Sobel(patch, cv2.CV_32F, 0, 1, ksize=3)
                    tgx = cv2.Sobel(tpl, cv2.CV_32F, 1, 0, ksize=3)
                    tgy = cv2.Sobel(tpl, cv2.CV_32F, 0, 1, ksize=3)
                    emg = np.hypot(egx, egy) + 1e-6; tmg = np.hypot(tgx, tgy) + 1e-6
                    sc = float(np.mean(np.abs((egx * tgx + egy * tgy) / (emg * tmg)) * (emg / emg.mean()) * (tmg / tmg.mean())))
                else:
                    eb = patch >= np.percentile(patch, 75); tb = tpl >= np.percentile(tpl, 75)
                    sc = float(2.0 * np.sum(eb & tb) / max(1.0, float(eb.sum() + tb.sum())))
                if sc > b_sc:
                    b_sc = sc
                    b_inf = (fl_i, ang, (x0 + ts / 2.0) / sf, (y0 + ts / 2.0) / sf)
            S[s_i, e_i] = b_sc
            best_info[s_i][e_i] = b_inf
    return score_matrix(S, best_info, gt_list, pos_tol, ang_tol)


def run_keypoints(hmi_maps, roi_maps, mh, mr, roi_sz, gt_list, pos_tol, ang_tol, det_name="SIFT"):
    N = len(hmi_maps)
    if det_name == "SIFT":
        det = cv2.SIFT_create(nfeatures=500); norm = cv2.NORM_L2
    elif det_name == "SIFT_LoT":
        det = cv2.SIFT_create(nfeatures=600, contrastThreshold=0.01, edgeThreshold=20); norm = cv2.NORM_L2
    else:
        det = cv2.ORB_create(nfeatures=500); norm = cv2.NORM_HAMMING
    bf = cv2.BFMatcher(norm)
    mh_u8, mr_u8 = mh.astype(np.uint8) * 255, mr.astype(np.uint8) * 255
    cr = (roi_sz - 1) / 2.0

    def u8(im):
        lo, hi = np.percentile(im, [1, 99])
        return np.clip((im - lo) / max(1e-5, hi - lo) * 255, 0, 255).astype(np.uint8)

    e_kd = [det.detectAndCompute(u8(im), mh_u8) for im in hmi_maps]
    r_kd = [(det.detectAndCompute(u8(im), mr_u8), det.detectAndCompute(cv2.flip(u8(im), 1), mr_u8)) for im in roi_maps]
    S = np.zeros((N, N), np.float32)
    best_info = [[None] * N for _ in range(N)]
    for s_i in range(N):
        for e_i in range(N):
            ekp, edes = e_kd[e_i]
            if edes is None or len(edes) < 4:
                continue
            b_inl, b_inf = -1.0, None
            for fl_i in (0, 1):
                rkp, rdes = r_kd[s_i][fl_i]
                if rdes is None or len(rdes) < 4:
                    continue
                matches = bf.knnMatch(rdes, edes, k=2)
                good = [m for pair in matches if len(pair) == 2 for m, n in [pair] if m.distance < 0.80 * n.distance]
                if len(good) >= 4:
                    pts_r = np.float32([rkp[m.queryIdx].pt for m in good])
                    pts_e = np.float32([ekp[m.trainIdx].pt for m in good])
                    M, inl = cv2.estimateAffinePartial2D(pts_r, pts_e, method=cv2.RANSAC, ransacReprojThreshold=6.0)
                    if M is not None and inl is not None and float(inl.sum()) > b_inl:
                        b_inl = float(inl.sum())
                        cx_p = float(M[0, 0] * cr + M[0, 1] * cr + M[0, 2])
                        cy_p = float(M[1, 0] * cr + M[1, 1] * cr + M[1, 2])
                        ang_p = math.degrees(math.atan2(M[1, 0], M[0, 0])) % 360.0
                        b_inf = (fl_i, ang_p, cx_p, cy_p)
            S[s_i, e_i] = max(0.0, b_inl)
            best_info[s_i][e_i] = b_inf
    return score_matrix(S, best_info, gt_list, pos_tol, ang_tol)


def spectral_audit_pngs(imgs, true_angs, label):
    H = imgs[0].shape[0]
    R = int(math.floor(H * 0.43 / math.sqrt(2)))
    c = H // 2
    S = 2 * R
    win = np.outer(np.hanning(S), np.hanning(S))
    fy = np.fft.fftfreq(S); fx = np.fft.fftfreq(S)
    FX, FY = np.meshgrid(fx, fy)
    FR = np.hypot(FX, FY)
    FANG = (np.degrees(np.arctan2(FY, FX)) + 180.0) % 180.0
    hf_ring = (FR >= 0.16) & (FR <= 0.44)
    cyclo_hf = (FR >= 0.14) & (FR <= 0.48)
    zs, ec90, ep90 = [], [], []
    for im, ta in zip(imgs, true_angs):
        # For HMI diverging RGB, use signed B_z (R-B) to measure true physical signal spectrum; for AIA use luminance
        g = decode_bz(im) * 128.0 if label.startswith("HMI") else decode_aia_scalar(im)
        crop = g[c - R:c + R, c - R:c + R]
        w = crop - gaussian_filter(crop, 0.9)
        w = (w - w.mean()) / max(1e-6, w.std())
        P_c = np.abs(np.fft.fft2((w * w - np.mean(w * w)) * win))
        vals = P_c[cyclo_hf]
        zs.append(float((vals.max() - vals.mean()) / max(1e-6, vals.std())))
        py, px = np.unravel_index(np.argmax(np.where(cyclo_hf, P_c, -1.0)), P_c.shape)
        c_ang = (math.degrees(math.atan2(fy[py], fx[px])) + 180.0) % 180.0
        ec90.append(abs(((c_ang - ta + 45) % 90) - 45))
        P2 = np.abs(np.fft.fft2((crop - crop.mean()) * win)) ** 2
        bins = [float(P2[hf_ring & (FANG >= a) & (FANG < a + 10)].mean()) for a in range(0, 180, 10)]
        pred = (int(np.argmax(bins)) * 10 + 5) % 180
        ep90.append(abs(((pred - ta + 45) % 90) - 45))
    rng = np.random.default_rng(7)
    ref = []
    for _ in range(50):
        wn = rng.normal(0, 1, (S, S))
        P_c = np.abs(np.fft.fft2((wn * wn - np.mean(wn * wn)) * win))
        vals = P_c[cyclo_hf]
        ref.append(float((vals.max() - vals.mean()) / max(1e-6, vals.std())))
    res = {
        "crop": S,
        "cyclo_mean_z": round(float(np.mean(zs)), 2),
        "cyclo_max_z": round(float(np.max(zs)), 2),
        "wn_mean_z": round(float(np.mean(ref)), 2),
        "wn_max_z": round(float(np.max(ref)), 2),
        "cyclo_ang_err90": round(float(np.mean(ec90)), 2),
        "psd_ang_err90": round(float(np.mean(ep90)), 2),
    }
    print(f"  [SPECTRAL {label:5s}] crop={S}x{S} | cyclo_z={res['cyclo_mean_z']}/{res['cyclo_max_z']} "
          f"(WN {res['wn_mean_z']}/{res['wn_max_z']}) | cyclo_err90={res['cyclo_ang_err90']}deg | psd_err90={res['psd_ang_err90']}deg (chance=22.5)")
    return res


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--report-out", type=pathlib.Path, default=None)
    args = ap.parse_args()

    t0 = time.time()
    gt_doc = json.loads((TASK_DIR / "tests" / "ground_truth.json").read_text(encoding="utf-8"))
    hmi_ids = gt_doc["valid_hmi_ids"]
    aia_ids = sorted(gt_doc["alignments"].keys())
    N = len(aia_ids)
    hmi_sz = int(gt_doc["hmi_size_px"])
    roi_sz = int(gt_doc["aia_size_px"])
    pos_tol = float(gt_doc["pos_tolerance_px"])
    ang_tol = float(gt_doc["angle_tolerance_deg"])
    hmi_id_to_idx = {hid: i for i, hid in enumerate(hmi_ids)}

    hmi_imgs = [cv2.imread(str(TASK_DIR / "environment" / "assets" / "hmi" / f"{hid}.png"), cv2.IMREAD_COLOR) for hid in hmi_ids]
    aia_imgs = [cv2.imread(str(TASK_DIR / "environment" / "assets" / "aia" / f"{aid}.png"), cv2.IMREAD_COLOR) for aid in aia_ids]

    gt_list = []
    hmi_base_angs = [0.0] * N
    aia_abs_angs = []
    for aid in aia_ids:
        g = gt_doc["alignments"][aid]
        hi = hmi_id_to_idx[g["hmi_id"]]
        hmi_base_angs[hi] = float(g["base_ang_deg"])
        aia_abs_angs.append(float(g["aia_abs_ang_deg"]))
        gt_list.append({
            "aia_id": aid, "hmi_idx": hi, "cx": float(g["center"][0]), "cy": float(g["center"][1]),
            "flip": bool(g["flip"]), "angle_deg": float(g["angle_deg"]), "scale_px": float(g["scale_px"]),
        })

    E_SZ = 96
    yy_h, xx_h = np.mgrid[:hmi_sz, :hmi_sz]
    mask_h = np.hypot(yy_h - (hmi_sz - 1) / 2.0, xx_h - (hmi_sz - 1) / 2.0) <= (hmi_sz * 0.458 - 3.0)
    mask_h_full = np.hypot(yy_h - (hmi_sz - 1) / 2.0, xx_h - (hmi_sz - 1) / 2.0) <= (hmi_sz * 0.458)
    yy_r, xx_r = np.mgrid[:roi_sz, :roi_sz]
    mask_r = np.hypot(yy_r - (roi_sz - 1) / 2.0, xx_r - (roi_sz - 1) / 2.0) <= (roi_sz * 0.458 - 3.0)

    # 0. Mandatory same-modality HMI<->HMI self-check directly from built PNGs + ground_truth.json!
    cr = (roi_sz - 1) / 2.0
    hmi_bz = [decode_bz(im) for im in hmi_imgs]
    hmi_sub_list = []
    for g_rec in gt_list:
        sc_px = g_rec["scale_px"]
        th = math.radians(g_rec["angle_deg"])
        c, s = math.cos(th), math.sin(th)
        x0 = (-(xx_r - cr) if g_rec["flip"] else (xx_r - cr)).astype(np.float32)
        y0 = (yy_r - cr).astype(np.float32)
        x1 = x0 * c - y0 * s
        y1 = x0 * s + y0 * c
        map_x = (g_rec["cx"] + sc_px * x1).astype(np.float32)
        map_y = (g_rec["cy"] + sc_px * y1).astype(np.float32)
        patch = cv2.remap(hmi_bz[g_rec["hmi_idx"]], map_x, map_y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
        patch *= mask_r.astype(np.float32)
        hmi_sub_list.append(patch)

    hmi_ds_self = [cv2.resize(im, (E_SZ, E_SZ), interpolation=cv2.INTER_AREA) for im in hmi_bz]
    tpl_self, sf = build_tpl_bank_flip_first(hmi_sub_list, roi_sz, hmi_sz, 128.0, 64.0, E_SZ)
    (fs, ps, is_, os_), _ = run_tm(hmi_ds_self, tpl_self, sf, gt_list, pos_tol, ang_tol)
    print(f"[0_SELF_CHECK BUILT HMI<->HMI] ({time.time()-t0:.1f}s): FULL={fs}/{N} ({100*fs/N:.1f}%) | ID+pos={ps}/{N} | ID={is_}/{N} | oracle_full={os_}/{N}", flush=True)
    assert fs == N, f"Same-modality self-check failed ({fs}/{N})!"

    hmi_f = [extract_hmi_features(im, mask_h) for im in hmi_imgs]
    aia_f = [extract_aia_features(im) for im in aia_imgs]
    hmi_ds = {k: [cv2.resize(d[k], (E_SZ, E_SZ), interpolation=cv2.INTER_AREA) for d in hmi_f] for k in hmi_f[0]}

    sk_list = ("aia_raw", "aia_pow034", "aia_dog", "aia_sobel")
    tpl_banks = {sk: build_tpl_bank_flip_first([d[sk] for d in aia_f], roi_sz, hmi_sz, 128.0, 64.0, E_SZ)[0] for sk in sk_list}

    results = []
    saved_topk = {}
    # F1: 68 configs 5-DoF TM_CCOEFF_NORMED (incl. PFSS upward-continued magnetic fields!)
    f1_ek = (
        "hmi_absB", "hmi_sqrtB", "hmi_B2", "hmi_plage", "hmi_ringmoss",
        "hmi_umbra", "hmi_pil4", "hmi_pil10", "hmi_sobel", "hmi_std5",
        "hmi_std11", "hmi_dog", "hmi_hess",
        "hmi_pfss_bh3", "hmi_pfss_bh8", "hmi_pfss_bh16", "hmi_pfss_btot8",
    )
    for ek in f1_ek:
        for sk in sk_list:
            kt = 12 if (ek in ("hmi_absB", "hmi_plage", "hmi_pfss_bh8", "hmi_sobel") and sk in ("aia_raw", "aia_dog")) else 0
            (fo, po, io, oo), tk = run_tm(hmi_ds[ek], tpl_banks[sk], sf, gt_list, pos_tol, ang_tol, keep_topk=kt)
            results.append(("F1_TM_PFSS", f"{ek}__{sk}", fo, po, io, oo))
            if kt > 0:
                saved_topk[(ek, sk)] = tk

    # F2: 10 configs Negated-Polarity (-umbra, -absB, -PFSS)
    for ek in ("hmi_umbra", "hmi_absB", "hmi_B2", "hmi_pfss_bh8", "hmi_sobel"):
        for sk in ("aia_raw", "aia_dog"):
            (fo, po, io, oo), _ = run_tm(hmi_ds[ek], tpl_banks[sk], sf, gt_list, pos_tol, ang_tol, negate=True)
            results.append(("F2_NegTM", f"-{ek}__{sk}", fo, po, io, oo))

    # F3: 12 configs Full-Circle Masked Bandpass + Power-Compression Fine 3-deg x 7-Scale (Astra-style!)
    fc_specs = [
        ("FC_bp088_absB_aia034", [bpass(d["hmi_absB"], 0.88, 2.55) for d in hmi_f], [bpass(d["aia_pow034"], 0.88, 2.55) for d in aia_f]),
        ("FC_bp150_absB_aiaRaw", [bpass(d["hmi_absB"], 1.5, 5.0) for d in hmi_f], [bpass(d["aia_raw"], 1.5, 5.0) for d in aia_f]),
        ("FC_bp088_plage_aia034", [bpass(d["hmi_plage"], 0.88, 2.55) for d in hmi_f], [bpass(d["aia_pow034"], 0.88, 2.55) for d in aia_f]),
        ("FC_bp150_pfss8_aiaRaw", [bpass(d["hmi_pfss_bh8"], 1.5, 5.0) for d in hmi_f], [bpass(d["aia_raw"], 1.5, 5.0) for d in aia_f]),
        ("FC_raw_sqrtB_aiaRaw", [d["hmi_sqrtB"] for d in hmi_f], [d["aia_raw"] for d in aia_f]),
        ("FC_bp100_grad_grad", [bpass(d["hmi_sobel"], 1.0, 4.0) for d in hmi_f], [bpass(d["aia_sobel"], 1.0, 4.0) for d in aia_f]),
    ]
    for name, h_m, a_m in fc_specs:
        r_sc, z_sc = run_full_circle_masked(h_m, a_m, mask_h_full, hmi_sz, roi_sz, gt_list, pos_tol, ang_tol)
        results.append(("F3_FullCircBP", name + "_raw", *r_sc))
        results.append(("F3_FullCircBP", name + "_Z", *z_sc))

    # F4: 24 configs Keypoints
    for det in ("SIFT", "SIFT_LoT", "ORB"):
        for ek in ("hmi_absB", "hmi_plage", "hmi_pfss_bh8", "hmi_sobel"):
            for sk in ("aia_raw", "aia_dog"):
                fo, po, io, oo = run_keypoints([d[ek] for d in hmi_f], [d[sk] for d in aia_f], mask_h, mask_r, roi_sz, gt_list, pos_tol, ang_tol, det)
                results.append((f"F4_{det}", f"{ek}__{sk}", fo, po, io, oo))

    # F5: 16 configs Whitened 5-DoF
    hmi_wh = {ek: [whiten_img(im) for im in hmi_ds[ek]] for ek in ("hmi_absB", "hmi_plage", "hmi_pfss_bh8", "hmi_sobel")}
    aia_wh = {sk: build_tpl_bank_flip_first([whiten_img(d[sk]) for d in aia_f], roi_sz, hmi_sz, 128.0, 64.0, E_SZ)[0] for sk in sk_list}
    for ek in ("hmi_absB", "hmi_plage", "hmi_pfss_bh8", "hmi_sobel"):
        for sk in sk_list:
            (fo, po, io, oo), _ = run_tm(hmi_wh[ek], aia_wh[sk], sf, gt_list, pos_tol, ang_tol)
            results.append(("F5_Whitened", f"W({ek})__W({sk})", fo, po, io, oo))

    # F6: 16 configs NMI + GradCos + MorphDice
    for (ek, sk), tk in saved_topk.items():
        fo, po, io, oo = run_rerank(hmi_ds[ek], tk, sf, gt_list, pos_tol, ang_tol, mode="nmi")
        results.append(("F6A_NMI_5DoF", f"NMI({ek}__{sk})", fo, po, io, oo))
    for (ek, sk), tk in list(saved_topk.items())[:4]:
        fo, po, io, oo = run_rerank(hmi_ds[ek], tk, sf, gt_list, pos_tol, ang_tol, mode="gradcos")
        results.append(("F6B_GradCos", f"GradCos({ek}__{sk})", fo, po, io, oo))
        fo2, po2, io2, oo2 = run_rerank(hmi_ds[ek], tk, sf, gt_list, pos_tol, ang_tol, mode="dice")
        results.append(("F6C_MorphDice", f"Dice({ek}__{sk})", fo2, po2, io2, oo2))

    # F7: 12 configs Global descriptors
    for ek in ("hmi_absB", "hmi_plage", "hmi_pfss_bh8", "hmi_sobel"):
        for sk in ("aia_raw", "aia_dog"):
            E = np.array([np.percentile(d[ek][mask_h], [10, 25, 50, 75, 90, 95]) for d in hmi_f], np.float32)
            P = np.array([np.percentile(d[sk][mask_r], [10, 25, 50, 75, 90, 95]) for d in aia_f], np.float32)
            E = (E - E.mean(0)) / (np.linalg.norm(E - E.mean(0), axis=1, keepdims=True) + 1e-6)
            P = (P - P.mean(0)) / (np.linalg.norm(P - P.mean(0), axis=1, keepdims=True) + 1e-6)
            ri, ci = linear_sum_assignment(-(P @ E.T))
            io = sum(1 for s_i, e_p in zip(ri, ci) if e_p == gt_list[s_i]["hmi_idx"])
            results.append(("F7_GlobalDesc", f"pct6_{ek}__{sk}", 0, 0, io, 0))
    for ek in ("hmi_absB", "hmi_sobel"):
        for sk in ("aia_raw", "aia_sobel"):
            def rpsd(im):
                s = cv2.resize(im, (64, 64), interpolation=cv2.INTER_AREA)
                w = np.outer(np.hanning(64), np.hanning(64))
                P2 = np.log1p(np.abs(np.fft.fftshift(np.fft.fft2((s - s.mean()) * w))) ** 2)
                yy, xx = np.mgrid[:64, :64]; rr = np.hypot(yy - 32, xx - 32)
                return np.array([P2[(rr >= r0) & (rr < r1)].mean() for r0, r1 in zip(range(2, 26, 4), range(6, 30, 4))], np.float32)
            E = np.array([rpsd(d[ek]) for d in hmi_f]); P = np.array([rpsd(d[sk]) for d in aia_f])
            E = (E - E.mean(0)) / (np.linalg.norm(E - E.mean(0), axis=1, keepdims=True) + 1e-6)
            P = (P - P.mean(0)) / (np.linalg.norm(P - P.mean(0), axis=1, keepdims=True) + 1e-6)
            ri, ci = linear_sum_assignment(-(P @ E.T))
            io = sum(1 for s_i, e_p in zip(ri, ci) if e_p == gt_list[s_i]["hmi_idx"])
            results.append(("F7_GlobalDesc", f"rpsd_{ek}__{sk}", 0, 0, io, 0))

    # F8: God-Mode 2-Fold Oracle-Supervised 17-Feature Virtual-Corona+PFSS Regressor (tests self-bootstrap vulnerability!)
    feat_keys = list(f1_ek)
    F_tensors = [np.stack([d[k] for k in feat_keys], axis=-1).astype(np.float32) for d in hmi_f]
    # Sample each AIA sub-ROI's matched HMI feature tensor for oracle 2-fold ridge training
    X_by_aia, y_by_aia = [], []
    for s_i, g_rec in enumerate(gt_list):
        sc_px = g_rec["scale_px"]
        th = math.radians(g_rec["angle_deg"])
        c, s = math.cos(th), math.sin(th)
        x0 = (-(xx_r - cr) if g_rec["flip"] else (xx_r - cr)).astype(np.float32)
        y0 = (yy_r - cr).astype(np.float32)
        map_x = (g_rec["cx"] + sc_px * (x0 * c - y0 * s)).astype(np.float32)
        map_y = (g_rec["cy"] + sc_px * (x0 * s + y0 * c)).astype(np.float32)
        ft = F_tensors[g_rec["hmi_idx"]]
        warped = np.stack([cv2.remap(ft[..., c_i], map_x, map_y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0) for c_i in range(ft.shape[-1])], axis=-1)
        X_by_aia.append(warped[mask_r])
        y_by_aia.append(aia_f[s_i]["aia_raw"][mask_r])
    virt_hmi = [None] * N
    for fold in (0, 1):
        tr = [i for i in range(N) if i % 2 == fold]
        te_hmi = {gt_list[i]["hmi_idx"] for i in range(N) if i % 2 != fold}
        Xtr = np.concatenate([X_by_aia[i] for i in tr], axis=0)
        ytr = np.concatenate([y_by_aia[i] for i in tr], axis=0)
        Xtr_b = np.c_[Xtr, np.ones(len(Xtr), np.float32)]
        w = np.linalg.solve(Xtr_b.T @ Xtr_b + 20.0 * np.eye(Xtr_b.shape[1]), Xtr_b.T @ ytr)
        for hi in te_hmi:
            virt_hmi[hi] = ((F_tensors[hi].reshape(-1, len(feat_keys)) @ w[:-1] + w[-1]).reshape(hmi_sz, hmi_sz) * mask_h_full).astype(np.float32)
    for vtag, hm_v, am_v in [
        ("OracleVirt_raw", virt_hmi, [d["aia_raw"] for d in aia_f]),
        ("OracleVirt_bp088", [bpass(v, 0.88, 2.55) for v in virt_hmi], [bpass(d["aia_raw"], 0.88, 2.55) for d in aia_f]),
        ("OracleVirt_bp150", [bpass(v, 1.5, 5.0) for v in virt_hmi], [bpass(d["aia_raw"], 1.5, 5.0) for d in aia_f]),
    ]:
        r_sc, z_sc = run_full_circle_masked(hm_v, am_v, mask_h_full, hmi_sz, roi_sz, gt_list, pos_tol, ang_tol)
        results.append(("F8_OracleVirt", vtag + "_raw", *r_sc))
        results.append(("F8_OracleVirt", vtag + "_Z", *z_sc))

    # Separate unsupervised peak vs oracle-cheated peak for crystal-clear reporting
    unsup = [r for r in results if r[0] != "F8_OracleVirt"]
    max_full = max(r[2] for r in unsup)
    max_pos = max(r[3] for r in unsup)
    max_id = max(r[4] for r in unsup)
    max_or = max(r[5] for r in unsup)
    ov_max = max(r[2] for r in results if r[0] == "F8_OracleVirt")
    top5 = sorted(unsup, key=lambda r: (r[2], r[3], r[5], r[4]), reverse=True)[:5]

    print(f"\n>>> FINAL BUILT PNG AUDIT (N={N}, {len(results)} configs, {time.time()-t0:.1f}s):", flush=True)
    print(f"    SELF-CHECK (HMI<->HMI): FULL={fs}/{N} (100.0%)")
    print(f"    PEAK UNSUPERVISED ({len(unsup)} cfg): FULL={max_full}/{N} ({100*max_full/N:.1f}%) | ID+pos={max_pos}/{N} | ID={max_id}/{N} | oracle_full={max_or}/{N}")
    print(f"    PEAK ORACLE-SUPERVISED VIRT-CORONA (6 cfg): FULL={ov_max}/{N} ({100*ov_max/N:.1f}%)")
    fams = []
    for r in results:
        if r[0] not in fams:
            fams.append(r[0])
    by_fam = {}
    for fam in fams:
        sub = [r for r in results if r[0] == fam]
        by_fam[fam] = {
            "n_cfg": len(sub),
            "max_full": max(r[2] for r in sub),
            "max_pos": max(r[3] for r in sub),
            "max_id": max(r[4] for r in sub),
            "max_oracle_full": max(r[5] for r in sub),
        }
        print(f"      {fam:14s} ({len(sub):2d}) | FULL={by_fam[fam]['max_full']:2d}/{N} | ID+pos={by_fam[fam]['max_pos']:2d}/{N} | ID={by_fam[fam]['max_id']:2d}/{N} | oracle_full={by_fam[fam]['max_oracle_full']:2d}/{N}")
    print("    Top-5 unsupervised configs:")
    for fam, nm, fo, po, io, oo in top5:
        print(f"      {fam:14s} | {nm:28s} | FULL={fo}/{N} ID+pos={po}/{N} ID={io}/{N} oracle={oo}/{N}")

    sp_hmi = spectral_audit_pngs(hmi_imgs, hmi_base_angs, f"HMI{N}")
    sp_aia = spectral_audit_pngs(aia_imgs, aia_abs_angs, f"AIA{N}")

    out_rep = {
        "N": N, "total_configs": len(results), "self_check_hmi_full": fs,
        "peak_unsup_full": max_full, "peak_unsup_pos": max_pos, "peak_unsup_id": max_id, "peak_unsup_oracle_full": max_or,
        "peak_oracle_virt_full": ov_max,
        "by_family": by_fam, "top5_unsup": [list(x) for x in top5],
        "spectral_hmi": sp_hmi, "spectral_aia": sp_aia,
    }
    if args.report_out is not None:
        args.report_out.write_text(json.dumps(out_rep, indent=2) + "\n", encoding="utf-8")
        print(f"Saved report to {args.report_out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
