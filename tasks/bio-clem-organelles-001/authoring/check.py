#!/usr/bin/env python3
"""
Standalone offline classical CV + whitened spectral + dual-channel + keypoint + NMI +
gradient/morphology + forensic spectral verification directly on the ACTUAL built PNG assets
in `tasks/bio-clem-organelles-001/environment/assets/{em,palm}/`.

Includes mandatory same-modality `EM_subROI <-> EM_full` self-check (must hit 100% N/N) using
the exact Flip-First-Then-CW-Rotate convention from `instruction.md`.
"""
from __future__ import annotations

import argparse
import json
import math
import pathlib
import sys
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


def extract_em_features(em_u8: np.ndarray, mask: np.ndarray) -> dict[str, np.ndarray]:
    f = em_u8.astype(np.float32)
    clahe = cv2.createCLAHE(clipLimit=2.5, tileGridSize=(8, 8)).apply(em_u8).astype(np.float32)
    m5 = uniform_filter(f, 9)
    std5 = np.sqrt(np.maximum(0.0, uniform_filter(f * f, 9) - m5 * m5))
    m11 = uniform_filter(f, 19)
    std11 = np.sqrt(np.maximum(0.0, uniform_filter(f * f, 19) - m11 * m11))
    gx = cv2.Sobel(f, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(f, cv2.CV_32F, 0, 1, ksize=3)
    sob = gaussian_filter(np.hypot(gx, gy), 3.0)
    g3 = gaussian_filter(f, 2.5)
    g10 = gaussian_filter(f, 9.0)
    fs = gaussian_filter(f, 2.2)
    fxx = cv2.Sobel(fs, cv2.CV_32F, 2, 0, ksize=3)
    fyy = cv2.Sobel(fs, cv2.CV_32F, 0, 2, ksize=3)
    fxy = cv2.Sobel(fs, cv2.CV_32F, 1, 1, ksize=3)
    tr = fxx + fyy
    det = np.sqrt(np.maximum(0.0, (fxx - fyy) ** 2 + 4.0 * fxy ** 2))
    hess = gaussian_filter(np.maximum(np.abs(0.5 * (tr + det)), np.abs(0.5 * (tr - det))), 3.0)
    ker = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15))
    bhat = gaussian_filter(cv2.morphologyEx(em_u8, cv2.MORPH_BLACKHAT, ker).astype(np.float32), 2.5)
    p25 = np.percentile(f[mask], 25)
    p15, p50 = np.percentile(f[mask], [15, 50])
    return {
        "em_raw": f,
        "em_inv": 255.0 - f,
        "em_inv_s4": gaussian_filter(255.0 - f, 4.0),
        "em_clahe_inv": 255.0 - clahe,
        "em_std5": std5,
        "em_std11": std11,
        "em_sobel": sob,
        "em_dog_dark": g10 - g3,
        "em_dog_bright": g3 - g10,
        "em_hess": hess,
        "em_bhat": bhat,
        "em_dark25": gaussian_filter((f < p25).astype(np.float32), 3.0),
        "em_mid_dark": gaussian_filter(((f >= p15) & (f <= p50)).astype(np.float32), 3.0),
    }


def extract_palm_features(bgr: np.ndarray) -> dict[str, np.ndarray]:
    er = bgr[..., 1].astype(np.float32)
    mi = 0.5 * (bgr[..., 0].astype(np.float32) + bgr[..., 2].astype(np.float32))
    s_sum = er + mi
    gx = cv2.Sobel(s_sum, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(s_sum, cv2.CV_32F, 0, 1, ksize=3)
    return {
        "palm_mito": mi,
        "palm_mito_s4": gaussian_filter(mi, 4.0),
        "palm_sum": s_sum,
        "palm_er": er,
        "palm_sobel": gaussian_filter(np.hypot(gx, gy), 3.0),
    }


def whiten_img(im: np.ndarray, eps: float = 1e-2) -> np.ndarray:
    f = im.astype(np.float32) - float(im.mean())
    F = np.fft.fft2(f)
    mag = np.abs(F)
    return np.real(np.fft.ifft2(F / (mag + eps * float(mag.mean() + 1e-6)))).astype(np.float32)


def build_tpl_bank_flip_first(
    roi_maps: list[np.ndarray],
    roi_sz: int,
    em_sz: int,
    r_em_nm: float,
    r_roi_nm: float,
    E_SZ: int,
    ang_step: float = 10.0,
    scales=(0.86, 0.95, 1.05, 1.15),
):
    scale_fac = E_SZ / float(em_sz)
    rc = (roi_sz - 1) / 2.0
    angs = np.arange(0.0, 360.0, ang_step)
    base_diam = 2.0 * (em_sz * 0.458) * (r_roi_nm / r_em_nm) * scale_fac
    sq_side0 = base_diam / math.sqrt(2.0)
    hs_src = int(round(roi_sz * 0.448 / math.sqrt(2.0)))
    ci = roi_sz // 2
    tpls = []
    for raw0 in roi_maps:
        raw = raw0.astype(np.float32)
        arr = []
        # EXACT Flip-First, Then Rotate Clockwise by `ang` convention!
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
        e_t = g["em_idx"]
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


def run_tm(em_ds, tpls, sf, gt_list, pos_tol, ang_tol, negate=False, keep_topk=0, workers=8):
    N = len(em_ds)
    S = np.full((N, N), -1e9, np.float32)
    best_info = [[None] * N for _ in range(N)]
    topk = [[[] for _ in range(N)] for _ in range(N)] if keep_topk > 0 else None

    def row_fn(s_i):
        rs = np.full(N, -1e9, np.float32)
        ri = [None] * N
        rtk = [[] for _ in range(N)] if keep_topk > 0 else None
        for e_i in range(N):
            em_im = em_ds[e_i]
            b_sc, b_inf = -1e9, None
            cands = []
            for tpl, fl_i, ang, ts in tpls[s_i]:
                res = cv2.matchTemplate(em_im, tpl, cv2.TM_CCOEFF_NORMED)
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


def run_dual(em_m, em_e, tpls_m, tpls_e, sf, gt_list, pos_tol, ang_tol, w_er=0.7, workers=8):
    N = len(em_m)
    S = np.full((N, N), -1e9, np.float32)
    best_info = [[None] * N for _ in range(N)]

    def row_fn(s_i):
        rs = np.full(N, -1e9, np.float32)
        ri = [None] * N
        for e_i in range(N):
            emm, eme = em_m[e_i], em_e[e_i]
            b_sc, b_inf = -1e9, None
            for (tm, fl_i, ang, ts), (te, _, _, _) in zip(tpls_m[s_i], tpls_e[s_i]):
                comb = cv2.matchTemplate(emm, tm, cv2.TM_CCOEFF_NORMED) + w_er * cv2.matchTemplate(eme, te, cv2.TM_CCOEFF_NORMED)
                _, mv, _, ml = cv2.minMaxLoc(comb)
                if mv > b_sc:
                    b_sc = mv
                    b_inf = (fl_i, ang, (ml[0] + ts / 2.0) / sf, (ml[1] + ts / 2.0) / sf)
            rs[e_i] = b_sc
            ri[e_i] = b_inf
        return s_i, rs, ri

    with ThreadPoolExecutor(max_workers=workers) as ex:
        for s_i, rs, ri in ex.map(row_fn, range(N)):
            S[s_i] = rs
            best_info[s_i] = ri
    return score_matrix(S, best_info, gt_list, pos_tol, ang_tol)


def run_rerank(em_ds, topk, sf, gt_list, pos_tol, ang_tol, mode="nmi"):
    N = len(em_ds)
    S = np.full((N, N), -1e9, np.float32)
    best_info = [[None] * N for _ in range(N)]
    for s_i in range(N):
        for e_i in range(N):
            em_im = em_ds[e_i]
            b_sc, b_inf = -1e9, None
            for _, fl_i, ang, x0, y0, ts, tpl in topk[s_i][e_i]:
                patch = em_im[y0:y0 + ts, x0:x0 + ts]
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


def run_keypoints(em_maps, roi_maps, me, mr, roi_sz, gt_list, pos_tol, ang_tol, det_name="SIFT"):
    N = len(em_maps)
    if det_name == "SIFT":
        det = cv2.SIFT_create(nfeatures=500); norm = cv2.NORM_L2
    elif det_name == "SIFT_LoT":
        det = cv2.SIFT_create(nfeatures=600, contrastThreshold=0.01, edgeThreshold=20); norm = cv2.NORM_L2
    else:
        det = cv2.ORB_create(nfeatures=500); norm = cv2.NORM_HAMMING
    bf = cv2.BFMatcher(norm)
    me_u8, mr_u8 = me.astype(np.uint8) * 255, mr.astype(np.uint8) * 255
    cr = (roi_sz - 1) / 2.0

    def u8(im):
        lo, hi = np.percentile(im, [1, 99])
        return np.clip((im - lo) / max(1e-5, hi - lo) * 255, 0, 255).astype(np.uint8)

    e_kd = [det.detectAndCompute(u8(im), me_u8) for im in em_maps]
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
        g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY).astype(np.float32) if im.ndim == 3 else im.astype(np.float32)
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
    print(f"  [SPECTRAL {label:4s}] crop={S}x{S} | cyclo_z={res['cyclo_mean_z']}/{res['cyclo_max_z']} "
          f"(WN {res['wn_mean_z']}/{res['wn_max_z']}) | cyclo_err90={res['cyclo_ang_err90']}deg | psd_err90={res['psd_ang_err90']}deg (chance=22.5)")
    return res


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--subroi-npz", type=pathlib.Path, default=None, help="Optional pre-extracted EM sub-ROI .npz for same-modality self-check")
    ap.add_argument("--report-out", type=pathlib.Path, default=None, help="Optional path to write JSON audit report")
    args = ap.parse_args()

    t0 = time.time()
    gt_doc = json.loads((TASK_DIR / "tests" / "ground_truth.json").read_text(encoding="utf-8"))
    em_ids = gt_doc["valid_em_ids"]
    palm_ids = sorted(gt_doc["alignments"].keys())
    N = len(palm_ids)
    em_sz = int(gt_doc["em_size_px"])
    roi_sz = int(gt_doc["palm_size_px"])
    pos_tol = float(gt_doc["pos_tolerance_px"])
    ang_tol = float(gt_doc["angle_tolerance_deg"])
    em_id_to_idx = {eid: i for i, eid in enumerate(em_ids)}

    em_imgs = [cv2.imread(str(TASK_DIR / "environment" / "assets" / "em" / f"{eid}.png"), cv2.IMREAD_GRAYSCALE) for eid in em_ids]
    palm_imgs = [cv2.imread(str(TASK_DIR / "environment" / "assets" / "palm" / f"{pid}.png"), cv2.IMREAD_COLOR) for pid in palm_ids]

    gt_list = []
    em_base_angs = [0.0] * N
    palm_abs_angs = []
    for pid in palm_ids:
        g = gt_doc["alignments"][pid]
        ei = em_id_to_idx[g["em_id"]]
        em_base_angs[ei] = float(g["base_ang_deg"])
        palm_abs_angs.append(float(g["palm_abs_ang_deg"]))
        gt_list.append({
            "palm_id": pid, "em_idx": ei, "cx": float(g["center"][0]), "cy": float(g["center"][1]),
            "flip": bool(g["flip"]), "angle_deg": float(g["angle_deg"]),
        })

    E_SZ = 96
    yy_e, xx_e = np.mgrid[:em_sz, :em_sz]
    mask_e = np.hypot(yy_e - (em_sz - 1) / 2.0, xx_e - (em_sz - 1) / 2.0) <= (em_sz * 0.458 - 3.0)
    yy_r, xx_r = np.mgrid[:roi_sz, :roi_sz]
    mask_r = np.hypot(yy_r - (roi_sz - 1) / 2.0, xx_r - (roi_sz - 1) / 2.0) <= (roi_sz * 0.458 - 3.0)

    # 0. Mandatory same-modality EM<->EM self-check on exact built EM PNGs!
    if args.subroi_npz is not None and args.subroi_npz.exists():
        em_sub_npz = np.load(args.subroi_npz)
        em_sub_list = [em_sub_npz[pid] for pid in palm_ids]
    else:
        cr = (roi_sz - 1) / 2.0
        em_sub_list = []
        for pid, g_rec in zip(palm_ids, gt_list):
            g_raw = gt_doc["alignments"][pid]
            sc_px = float(g_raw.get("scale_px", 1.0))
            th = math.radians(g_rec["angle_deg"])
            c, s = math.cos(th), math.sin(th)
            x0 = (-(xx_r - cr) if g_rec["flip"] else (xx_r - cr)).astype(np.float32)
            y0 = (yy_r - cr).astype(np.float32)
            x1 = x0 * c - y0 * s
            y1 = x0 * s + y0 * c
            map_x = (g_rec["cx"] + sc_px * x1).astype(np.float32)
            map_y = (g_rec["cy"] + sc_px * y1).astype(np.float32)
            patch = cv2.remap(em_imgs[g_rec["em_idx"]].astype(np.float32), map_x, map_y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
            patch *= mask_r.astype(np.float32)
            em_sub_list.append(patch)
    em_ds_self = [cv2.resize(im.astype(np.float32), (E_SZ, E_SZ), interpolation=cv2.INTER_AREA) for im in em_imgs]
    tpl_self, sf = build_tpl_bank_flip_first(em_sub_list, roi_sz, em_sz, 2050.0, 1150.0, E_SZ)
    (fs, ps, is_, os_), _ = run_tm(em_ds_self, tpl_self, sf, gt_list, pos_tol, ang_tol)
    print(f"[0_SELF_CHECK BUILT EM<->EM] ({time.time()-t0:.1f}s): FULL={fs}/{N} ({100*fs/N:.1f}%) | ID+pos={ps}/{N} | ID={is_}/{N} | oracle_full={os_}/{N}", flush=True)
    assert fs == N, f"Same-modality self-check failed ({fs}/{N})!"

    em_f = [extract_em_features(im, mask_e) for im in em_imgs]
    pa_f = [extract_palm_features(im) for im in palm_imgs]
    em_ds = {k: [cv2.resize(d[k], (E_SZ, E_SZ), interpolation=cv2.INTER_AREA) for d in em_f] for k in em_f[0]}

    sk_list = ("palm_mito", "palm_mito_s4", "palm_sum", "palm_er")
    tpl_banks = {sk: build_tpl_bank_flip_first([d[sk] for d in pa_f], roi_sz, em_sz, 2050.0, 1150.0, E_SZ)[0] for sk in sk_list}

    results = []
    saved_topk = {}
    # F1: 48 configs 5-DoF TM_CCOEFF_NORMED
    for ek in ("em_raw", "em_inv", "em_inv_s4", "em_clahe_inv", "em_std5", "em_std11",
               "em_sobel", "em_dog_dark", "em_hess", "em_bhat", "em_dark25", "em_mid_dark"):
        for sk in sk_list:
            kt = 12 if (ek in ("em_raw", "em_clahe_inv", "em_dark25", "em_hess") and sk in ("palm_mito", "palm_sum")) else 0
            (fo, po, io, oo), tk = run_tm(em_ds[ek], tpl_banks[sk], sf, gt_list, pos_tol, ang_tol, keep_topk=kt)
            results.append(("F1_TM_5DoF", f"{ek}__{sk}", fo, po, io, oo))
            if kt > 0:
                saved_topk[(ek, sk)] = tk
    # F2: 8 configs -TM
    for ek in ("em_raw", "em_dog_bright", "em_clahe_inv", "em_mid_dark"):
        for sk in ("palm_mito", "palm_sum"):
            (fo, po, io, oo), _ = run_tm(em_ds[ek], tpl_banks[sk], sf, gt_list, pos_tol, ang_tol, negate=True)
            results.append(("F2_NegTM", f"-{ek}__{sk}", fo, po, io, oo))
    # F3: 12 configs Dual-Channel
    for ek_m in ("em_clahe_inv", "em_dark25", "em_mid_dark", "em_bhat", "em_dog_dark", "em_hess"):
        for ek_e in ("em_hess", "em_sobel"):
            fo, po, io, oo = run_dual(em_ds[ek_m], em_ds[ek_e], tpl_banks["palm_mito"], tpl_banks["palm_er"], sf, gt_list, pos_tol, ang_tol)
            results.append(("F3_DualCh", f"M:{ek_m}+E:{ek_e}", fo, po, io, oo))
    # F4: 24 configs Keypoints
    for det in ("SIFT", "SIFT_LoT", "ORB"):
        for ek in ("em_raw", "em_inv", "em_clahe_inv", "em_hess"):
            for sk in ("palm_mito", "palm_sum"):
                fo, po, io, oo = run_keypoints([d[ek] for d in em_f], [d[sk] for d in pa_f], mask_e, mask_r, roi_sz, gt_list, pos_tol, ang_tol, det)
                results.append((f"F4_{det}", f"{ek}__{sk}", fo, po, io, oo))
    # F5: 16 configs Whitened 5-DoF
    em_wh = {ek: [whiten_img(im) for im in em_ds[ek]] for ek in ("em_raw", "em_inv", "em_clahe_inv", "em_sobel")}
    pa_wh = {sk: build_tpl_bank_flip_first([whiten_img(d[sk]) for d in pa_f], roi_sz, em_sz, 2050.0, 1150.0, E_SZ)[0] for sk in ("palm_mito", "palm_sum", "palm_sobel", "palm_er")}
    for ek in ("em_raw", "em_inv", "em_clahe_inv", "em_sobel"):
        for sk in ("palm_mito", "palm_sum", "palm_sobel", "palm_er"):
            (fo, po, io, oo), _ = run_tm(em_wh[ek], pa_wh[sk], sf, gt_list, pos_tol, ang_tol)
            results.append(("F5_Whitened", f"W({ek})__W({sk})", fo, po, io, oo))
    # F6: 16 configs NMI + GradCos + MorphDice
    for (ek, sk), tk in saved_topk.items():
        fo, po, io, oo = run_rerank(em_ds[ek], tk, sf, gt_list, pos_tol, ang_tol, mode="nmi")
        results.append(("F6A_NMI_5DoF", f"NMI({ek}__{sk})", fo, po, io, oo))
    for (ek, sk), tk in list(saved_topk.items())[:4]:
        fo, po, io, oo = run_rerank(em_ds[ek], tk, sf, gt_list, pos_tol, ang_tol, mode="gradcos")
        results.append(("F6B_GradCos", f"GradCos({ek}__{sk})", fo, po, io, oo))
        fo2, po2, io2, oo2 = run_rerank(em_ds[ek], tk, sf, gt_list, pos_tol, ang_tol, mode="dice")
        results.append(("F6C_MorphDice", f"Dice({ek}__{sk})", fo2, po2, io2, oo2))
    # F7: 12 configs Global descriptors
    for ek in ("em_raw", "em_inv", "em_std5", "em_sobel"):
        for sk in ("palm_mito", "palm_sum"):
            E = np.array([np.percentile(d[ek][mask_e], [10, 25, 50, 75, 90, 95]) for d in em_f], np.float32)
            P = np.array([np.percentile(d[sk][mask_r], [10, 25, 50, 75, 90, 95]) for d in pa_f], np.float32)
            E = (E - E.mean(0)) / (np.linalg.norm(E - E.mean(0), axis=1, keepdims=True) + 1e-6)
            P = (P - P.mean(0)) / (np.linalg.norm(P - P.mean(0), axis=1, keepdims=True) + 1e-6)
            ri, ci = linear_sum_assignment(-(P @ E.T))
            io = sum(1 for s_i, e_p in zip(ri, ci) if e_p == gt_list[s_i]["em_idx"])
            results.append(("F7_GlobalDesc", f"pct6_{ek}__{sk}", 0, 0, io, 0))
    for ek in ("em_inv", "em_sobel"):
        for sk in ("palm_mito", "palm_sum"):
            def rpsd(im):
                s = cv2.resize(im, (64, 64), interpolation=cv2.INTER_AREA)
                w = np.outer(np.hanning(64), np.hanning(64))
                P2 = np.log1p(np.abs(np.fft.fftshift(np.fft.fft2((s - s.mean()) * w))) ** 2)
                yy, xx = np.mgrid[:64, :64]; rr = np.hypot(yy - 32, xx - 32)
                return np.array([P2[(rr >= r0) & (rr < r1)].mean() for r0, r1 in zip(range(2, 26, 4), range(6, 30, 4))], np.float32)
            E = np.array([rpsd(d[ek]) for d in em_f]); P = np.array([rpsd(d[sk]) for d in pa_f])
            E = (E - E.mean(0)) / (np.linalg.norm(E - E.mean(0), axis=1, keepdims=True) + 1e-6)
            P = (P - P.mean(0)) / (np.linalg.norm(P - P.mean(0), axis=1, keepdims=True) + 1e-6)
            ri, ci = linear_sum_assignment(-(P @ E.T))
            io = sum(1 for s_i, e_p in zip(ri, ci) if e_p == gt_list[s_i]["em_idx"])
            results.append(("F7_GlobalDesc", f"rpsd_{ek}__{sk}", 0, 0, io, 0))

    max_full = max(r[2] for r in results)
    max_pos = max(r[3] for r in results)
    max_id = max(r[4] for r in results)
    max_or = max(r[5] for r in results)
    print(f"\n>>> FINAL BUILT PNG AUDIT (N={N}, {len(results)} configs, {time.time()-t0:.1f}s):", flush=True)
    print(f"    SELF-CHECK (EM<->EM): FULL={fs}/{N} (100.0%)")
    print(f"    PEAK CROSS-MODAL    : FULL={max_full}/{N} ({100*max_full/N:.1f}%) | ID+pos={max_pos}/{N} | ID={max_id}/{N} | oracle_full={max_or}/{N}")
    fams = []
    for r in results:
        if r[0] not in fams: fams.append(r[0])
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

    sp_em = spectral_audit_pngs(em_imgs, em_base_angs, f"EM{N}")
    sp_pa = spectral_audit_pngs(palm_imgs, palm_abs_angs, f"PA{N}")

    out_rep = {
        "N": N, "total_configs": len(results), "self_check_em_full": fs,
        "peak_full": max_full, "peak_pos": max_pos, "peak_id": max_id, "peak_oracle_full": max_or,
        "by_family": by_fam, "spectral_em": sp_em, "spectral_palm": sp_pa,
    }
    if args.report_out is not None:
        args.report_out.write_text(json.dumps(out_rep, indent=2) + "\n", encoding="utf-8")
        print(f"Saved report to {args.report_out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
