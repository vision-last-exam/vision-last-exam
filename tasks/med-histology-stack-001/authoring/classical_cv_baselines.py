#!/usr/bin/env python3
"""Comprehensive reproducible red-team benchmark for med-histology-stack-001
(3-section sub-FOV stack: ref 480x480 um [384px], mid/ihc 260x260 um [208px]).

Uses proper untruncated cv2.GaussianBlur(..., (0, 0), sigma) across all attacks:
  1. 0-image metadata / byte-size / ordering / random O(2) best-of-2000 attacks.
  2. Keypoint descriptors: SIFT, RootSIFT, ORB x {Gray, CLAHE, NucleiProxy}.
  3. Inscribed-disk masked sliding NCC (zero skipped angles, zero discarded corners!)
     across GrayInv, CLAHEInv, LumenSoft, LAB-L, BlueExcess, InvRed, ODRed,
     SobelMag, Canny, DoG, 8ch-MIND, Ruifrok-H, HED-H, KMeans, Otsu, and
     RuifrokH-vs-BmR across sigma in {0.0, 0.75, 1.0, 1.25, 1.5, 2.0, 3.0}.
  4. No-wrap sliding-window Mutual Information & Normalized Mutual Information
     (bins={16, 24, 32}, sigma={0.0, 1.5}) for Gray, LumenSoft, LAB-L, RuifH-InvR, RuifH-BmR.
  5. Chained 3-section hybrids & r+m pose-volume fusion (including LumenSoft-aligned
     mid + MI/NMI/NCC r+m->ihc and RuifH-BmR-s1.5 + mid fusion!).
  6. Rotation-invariant HOG+LBP+FFT tabular ML + cheating LOLO LogReg chirality.
  7. Popescu-Farid 2D FFT resampling-lattice angle-recovery attacks.

Every attack outputs a schema-valid answer.json graded by tests/evaluate.py.
"""

from __future__ import annotations

import json
from typing import Any
import math
import subprocess
import sys
import tempfile
from collections.abc import Callable
from pathlib import Path

import cv2
import numpy as np
from PIL import Image
from scipy.optimize import linear_sum_assignment
from sklearn.linear_model import LogisticRegression
from sklearn.neighbors import NearestNeighbors
from sklearn.preprocessing import StandardScaler

TASK_DIR = Path(__file__).resolve().parent.parent
ASSETS_DIR = TASK_DIR / "environment" / "assets"
GT_PATH = TASK_DIR / "tests" / "gt.json"
EVAL_PY = TASK_DIR / "tests" / "evaluate.py"
OUT_JSON = Path(__file__).resolve().parent / "classical_cv_results.json"


def hem_od(rgb: np.ndarray, *, hed_basis: bool = False) -> np.ndarray:
    od = -np.log(np.clip(rgb.astype(np.float32) / 255.0, 1.0 / 255.0, 1.0))
    if hed_basis:
        mat = np.array([[0.650, 0.704, 0.286], [0.072, 0.990, 0.105], [0.268, 0.570, 0.776]], dtype=np.float32)
    else:
        h_vec = np.array([0.650, 0.704, 0.286], dtype=np.float32)
        e_vec = np.array([0.072, 0.990, 0.105], dtype=np.float32)
        mat = np.stack([h_vec, e_vec, np.cross(h_vec, e_vec)], axis=0)
    mat = mat / np.linalg.norm(mat, axis=1, keepdims=True)
    return np.clip((od.reshape(-1, 3) @ np.linalg.inv(mat))[:, 0].reshape(rgb.shape[:2]), 0.0, None).astype(np.float32)


def blur0(arr: np.ndarray, sigma: float) -> np.ndarray:
    return cv2.GaussianBlur(arr, (0, 0), sigma).astype(np.float32) if sigma > 0.0 else arr.astype(np.float32)


def ihc_inv_red(rgb: np.ndarray) -> np.ndarray:
    return (1.0 - rgb[:, :, 0].astype(np.float32) / 255.0).astype(np.float32)


def od_red(rgb: np.ndarray) -> np.ndarray:
    return (-np.log(np.clip(rgb[:, :, 0].astype(np.float32) / 255.0, 1.0 / 255.0, 1.0))).astype(np.float32)


def blue_excess(rgb: np.ndarray) -> np.ndarray:
    return np.clip((rgb[:, :, 2].astype(np.float32) - rgb[:, :, 0].astype(np.float32)) / 255.0, 0.0, 1.0).astype(np.float32)


def gray_inv(rgb: np.ndarray, sigma: float = 1.5) -> np.ndarray:
    return blur0(1.0 - cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY).astype(np.float32) / 255.0, sigma)


def clahe_inv(rgb: np.ndarray, sigma: float = 1.5) -> np.ndarray:
    g = cv2.createCLAHE(2.0, (8, 8)).apply(cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY))
    return blur0(1.0 - g.astype(np.float32) / 255.0, sigma)


def lumen_soft(rgb: np.ndarray, sigma: float = 0.0) -> np.ndarray:
    hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV)
    lum = (hsv[:, :, 2].astype(np.float32) / 255.0) * (1.0 - hsv[:, :, 1].astype(np.float32) / 255.0)
    p10, p95 = np.percentile(lum, [10, 95])
    return blur0(np.clip((lum - p10) / (p95 - p10 + 1e-6), 0.0, 1.0).astype(np.float32), sigma)


def lab_l_inv(rgb: np.ndarray, sigma: float = 1.5) -> np.ndarray:
    return blur0(1.0 - cv2.cvtColor(rgb, cv2.COLOR_RGB2LAB)[:, :, 0].astype(np.float32) / 255.0, sigma)


def sobel_mag(rgb: np.ndarray, sigma: float = 1.5) -> np.ndarray:
    g = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY).astype(np.float32)
    return blur0(cv2.magnitude(cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=3), cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=3)), sigma)


def canny_sm(rgb: np.ndarray) -> np.ndarray:
    c = cv2.Canny(cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY), 40, 120).astype(np.float32) / 255.0
    return blur0(c, 2.0)


def dog_arr(arr: np.ndarray) -> np.ndarray:
    return (blur0(arr, 1.0) - blur0(arr, 4.0)).astype(np.float32)


def mind_desc(gray_f32: np.ndarray, radius: int = 2) -> np.ndarray:
    g = blur0(gray_f32, 1.0)
    shifts = [(-radius, 0), (radius, 0), (0, -radius), (0, radius), (-radius, -radius), (-radius, radius), (radius, -radius), (radius, radius)]
    d_stack = np.stack([blur0((g - np.roll(np.roll(g, dy, axis=0), dx, axis=1)) ** 2, 1.5) for dy, dx in shifts], axis=-1)
    var = np.mean(d_stack, axis=-1, keepdims=True) + 1e-4
    m = np.exp(-d_stack / var)
    return (m / (np.max(m, axis=-1, keepdims=True) + 1e-6)).astype(np.float32)


def q_bins(x: np.ndarray, bins: int) -> np.ndarray:
    lo, hi = np.percentile(x, [1, 99])
    return np.clip(((x - lo) / (hi - lo + 1e-9) * bins).astype(np.int32), 0, bins - 1)


def grade_prediction(pred_dict: dict[str, Any]) -> dict[str, Any]:
    with tempfile.TemporaryDirectory() as td:
        pred_p, rew_p, rep_p = Path(td) / "answer.json", Path(td) / "reward.txt", Path(td) / "report.json"
        pred_p.write_text(json.dumps(pred_dict), encoding="utf-8")
        subprocess.run(
            [sys.executable, str(EVAL_PY), "--gt", str(GT_PATH), "--pred", str(pred_p), "--reward", str(rew_p), "--report", str(rep_p)],
            check=True,
            capture_output=True,
            text=True,
        )
        return json.loads(rep_p.read_text(encoding="utf-8"))


def solve_level_hungarian(
    tgt_ids: list[str],
    score: np.ndarray,
    flip_mat: np.ndarray | None = None,
    ang_mat: np.ndarray | None = None,
) -> list[tuple[int, str, str, float]]:
    rows, cols = linear_sum_assignment(-score)
    return [
        (
            int(r),
            tgt_ids[int(c)],
            "flipped" if (flip_mat is not None and bool(flip_mat[r, c])) else "unflipped",
            round(float(ang_mat[r, c]) % 360.0, 1) if ang_mat is not None else 0.0,
        )
        for r, c in zip(rows, cols, strict=True)
    ]


def pack_pred(
    ref_ids: list[str],
    mid_assign: list[tuple[int, str, str, float]],
    ihc_assign: list[tuple[int, str, str, float]],
) -> dict[str, dict[str, object]]:
    out: dict[str, dict[str, object]] = {rid: {} for rid in ref_ids}
    for r, tid, ch, ang in mid_assign:
        out[ref_ids[r]].update({"mid_id": tid, "mid_chirality": ch, "mid_ccw_deg": 0.0 if ang >= 360.0 else ang})
    for r, tid, ch, ang in ihc_assign:
        out[ref_ids[r]].update({"ihc_id": tid, "ihc_chirality": ch, "ihc_ccw_deg": 0.0 if ang >= 360.0 else ang})
    return out


def vol_to_hung(vol: np.ndarray, tgt_ids: list[str]) -> list[tuple[int, str, str, float]]:
    n_ref, n_tgt, _, n_ang = vol.shape
    sc = np.full((n_ref, n_tgt), -1e9, dtype=np.float64)
    flm = np.zeros((n_ref, n_tgt), dtype=bool)
    am = np.zeros((n_ref, n_tgt), dtype=np.float64)
    step = 360.0 / float(n_ang)
    for i in range(n_ref):
        for j in range(n_tgt):
            idx = int(np.argmax(vol[i, j]))
            fi, ai = divmod(idx, n_ang)
            sc[i, j] = float(vol[i, j, fi, ai])
            flm[i, j] = fi == 1
            am[i, j] = ai * step
    return solve_level_hungarian(tgt_ids, sc, flm, am)


def disk_ncc_volume(
    pa: list[np.ndarray],
    pb: list[np.ndarray],
    fa_fn: Callable[[np.ndarray], np.ndarray],
    fb_fn: Callable[[np.ndarray], np.ndarray],
    ch: int = 1,
    sza: int = 120,
    n_ang: int = 72,
    scale: float = 1.0,
) -> np.ndarray:
    """Inscribed circular-mask sliding NCC (zero skipped angles, zero border bleed)."""
    szb = int(round(sza * (pb[0].shape[0] / float(pa[0].shape[0])) * scale))
    fa = [fa_fn(cv2.resize(p, (sza, sza), interpolation=cv2.INTER_AREA)) for p in pa]
    fb = [fb_fn(cv2.resize(p, (szb, szb), interpolation=cv2.INTER_AREA)) for p in pb]
    if ch == 1:
        r_m = int(math.floor(szb * 0.48))
        d_m = 2 * r_m
        if d_m >= sza:
            d_m = sza - 2 if (sza - 2) % 2 == 0 else sza - 3
            r_m = d_m // 2
        yy, xx = np.ogrid[:d_m, :d_m]
        mk = ((xx - (d_m - 1) / 2.0) ** 2 + (yy - (d_m - 1) / 2.0) ** 2 <= r_m**2).astype(np.float32)
        mk_n = float(mk.sum())
        p_sz = 1 << (sza + d_m - 1).bit_length()
        n_ref, n_tgt = len(pa), len(pb)
        pad1 = np.zeros((n_ref, p_sz, p_sz), dtype=np.float32)
        pad2 = np.zeros((n_ref, p_sz, p_sz), dtype=np.float32)
        for i, a in enumerate(fa):
            pad1[i, :sza, :sza] = a
            pad2[i, :sza, :sza] = a * a
        f1 = np.fft.rfft2(pad1)
        f2 = np.fft.rfft2(pad2)
        fm = np.conj(np.fft.rfft2(np.pad(mk, ((0, p_sz - d_m), (0, p_sz - d_m)))))
        sl = slice(0, sza - d_m + 1)
        sa = np.fft.irfft2(f1 * fm, s=(p_sz, p_sz))[:, sl, :][:, :, sl]
        sa2 = np.fft.irfft2(f2 * fm, s=(p_sz, p_sz))[:, sl, :][:, :, sl]
        da = np.maximum(sa2 - sa * sa / mk_n, 0.0)
        angles = np.linspace(0.0, 360.0, n_ang, endpoint=False)
        vol = np.full((n_ref, n_tgt, 2, n_ang), -1.0, dtype=np.float32)
        bp = np.zeros((p_sz, p_sz), dtype=np.float32)
        st = (szb - d_m) // 2
        for j in range(n_tgt):
            for fi, fl in enumerate((False, True)):
                b0 = fb[j][:, ::-1].copy() if fl else fb[j]
                for ai, a in enumerate(angles):
                    mat = cv2.getRotationMatrix2D(((szb - 1) / 2.0, (szb - 1) / 2.0), float(a), 1.0)
                    br = cv2.warpAffine(b0, mat, (szb, szb), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
                    bc = br[st : st + d_m, st : st + d_m] * mk
                    bt = (bc - float(bc.sum()) / mk_n) * mk
                    db = float((bt * bt).sum())
                    if db < 1e-8:
                        continue
                    bp[:d_m, :d_m] = bt
                    num = np.fft.irfft2(f1 * np.conj(np.fft.rfft2(bp)), s=(p_sz, p_sz))[:, sl, :][:, :, sl]
                    vol[:, j, fi, ai] = np.max(np.where(da > 1e-6, num / np.sqrt(da * db + 1e-12), -1.0), axis=(1, 2))
        return vol
    r_m = int(math.floor(szb * 0.48))
    d_m = 2 * r_m
    yy, xx = np.ogrid[:d_m, :d_m]
    cm = ((xx - r_m + 0.5) ** 2 + (yy - r_m + 0.5) ** 2 <= (r_m - 0.5) ** 2).astype(np.uint8)
    n_ref, n_tgt = len(pa), len(pb)
    angles = np.linspace(0.0, 360.0, n_ang, endpoint=False)
    vol = np.full((n_ref, n_tgt, 2, n_ang), -1e9, dtype=np.float32)

    for j in range(n_tgt):
        for fi, fl in enumerate((False, True)):
            b0 = fb[j][:, ::-1].copy() if fl else fb[j]
            for ai, a in enumerate(angles):
                mat = cv2.getRotationMatrix2D(((szb - 1) / 2.0, (szb - 1) / 2.0), float(a), 1.0)
                br = cv2.warpAffine(b0, mat, (szb, szb), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
                bt = br[szb // 2 - r_m : szb // 2 + r_m, szb // 2 - r_m : szb // 2 + r_m]
                for i in range(n_ref):
                    acc = np.zeros((sza - d_m + 1, sza - d_m + 1), dtype=np.float32)
                    for c_idx in range(ch):
                        acc += np.nan_to_num(
                            cv2.matchTemplate(fa[i][:, :, c_idx], bt[:, :, c_idx], cv2.TM_CCOEFF_NORMED, mask=cm),
                            nan=0.0,
                        )
                    vol[i, j, fi, ai] = float((acc / float(ch)).max())
    return vol


def nmi_slide_volume(
    pa: list[np.ndarray],
    pb: list[np.ndarray],
    fa_fn: Callable[[np.ndarray], np.ndarray],
    fb_fn: Callable[[np.ndarray], np.ndarray],
    bins: int = 24,
    normalized: bool = True,
    sza: int = 84,
    step: int = 3,
    n_ang: int = 72,
) -> np.ndarray:
    szb = int(round(sza * (pb[0].shape[0] / float(pa[0].shape[0]))))
    fa = [fa_fn(cv2.resize(p, (sza, sza), interpolation=cv2.INTER_AREA)) for p in pa]
    fb = [fb_fn(cv2.resize(p, (szb, szb), interpolation=cv2.INTER_AREA)) for p in pb]
    r_m = int(math.floor(szb * 0.45))
    d_m = 2 * r_m
    yy, xx = np.ogrid[:d_m, :d_m]
    cm = (xx - r_m + 0.5) ** 2 + (yy - r_m + 0.5) ** 2 <= (r_m - 0.5) ** 2
    n_ref, n_tgt = len(pa), len(pb)
    win_q: list[list[np.ndarray]] = []
    win_h: list[list[float]] = []
    for i in range(n_ref):
        qa = q_bins(fa[i], bins)
        wq: list[np.ndarray] = []
        wh: list[float] = []
        for y0 in range(0, sza - d_m + 1, step):
            for x0 in range(0, sza - d_m + 1, step):
                w = qa[y0 : y0 + d_m, x0 : x0 + d_m][cm]
                h = np.bincount(w, minlength=bins)
                p = h[h > 0] / float(w.size)
                wq.append(w * bins)
                wh.append(float(-np.sum(p * np.log(p))))
        win_q.append(wq)
        win_h.append(wh)
    inv_n = 1.0 / float(win_q[0][0].size)
    angles = np.linspace(0.0, 360.0, n_ang, endpoint=False)
    vol = np.full((n_ref, n_tgt, 2, n_ang), -1e9, dtype=np.float32)

    for j in range(n_tgt):
        for fi, fl in enumerate((False, True)):
            b0 = fb[j][:, ::-1].copy() if fl else fb[j]
            for ai, a in enumerate(angles):
                mat = cv2.getRotationMatrix2D(((szb - 1) / 2.0, (szb - 1) / 2.0), float(a), 1.0)
                br = cv2.warpAffine(b0, mat, (szb, szb), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
                qb = q_bins(br[szb // 2 - r_m : szb // 2 + r_m, szb // 2 - r_m : szb // 2 + r_m][cm], bins)
                hb = np.bincount(qb, minlength=bins)
                pb_arr = hb[hb > 0] * inv_n
                hb_ent = float(-np.sum(pb_arr * np.log(pb_arr)))
                for i in range(n_ref):
                    bv = -1e9
                    wq_l, wh_l = win_q[i], win_h[i]
                    for wi in range(len(wq_l)):
                        hxy = np.bincount(wq_l[wi] + qb, minlength=bins * bins)
                        pxy = hxy[hxy > 0] * inv_n
                        h_joint = float(-np.sum(pxy * np.log(pxy)))
                        v = (wh_l[wi] + hb_ent) / (h_joint + 1e-12) if normalized else (wh_l[wi] + hb_ent - h_joint)
                        if v > bv:
                            bv = v
                    vol[i, j, fi, ai] = bv
    return vol


def overlap_ncc_volume(
    ma_al: list[np.ndarray],
    mask_al: list[np.ndarray],
    pb: list[np.ndarray],
    fa_fn: Callable[[np.ndarray], np.ndarray],
    fb_fn: Callable[[np.ndarray], np.ndarray],
    sz: int = 80,
    n_ang: int = 72,
) -> np.ndarray:
    """Exact step=1 zero-bleed valid-overlap Pearson NCC via batched 2D FFT."""
    n_ref, n_tgt = len(ma_al), len(pb)
    fa = [fa_fn(cv2.resize(p, (sz, sz), interpolation=cv2.INTER_AREA)) for p in ma_al]
    ms = [(cv2.resize(m.astype(np.uint8), (sz, sz), interpolation=cv2.INTER_NEAREST) > 0).astype(np.float32) for m in mask_al]
    fb = [fb_fn(cv2.resize(p, (sz, sz), interpolation=cv2.INTER_AREA)) for p in pb]
    pad_n = 128
    max_sh = max(2, int(round(sz * 0.275)))
    min_ov = 0.40 * float(sz * sz)
    sh_idx = np.arange(-max_sh, max_sh + 1) % pad_n

    def _pad_batch(arrs: list[np.ndarray]) -> np.ndarray:
        out = np.zeros((len(arrs), pad_n, pad_n), dtype=np.float32)
        for k, x in enumerate(arrs):
            out[k, :sz, :sz] = x
        return out

    fma_f = np.fft.rfft2(_pad_batch(ms))
    fa1_f = np.fft.rfft2(_pad_batch([fa[i] * ms[i] for i in range(n_ref)]))
    fa2_f = np.fft.rfft2(_pad_batch([fa[i] * fa[i] * ms[i] for i in range(n_ref)]))
    angles = np.linspace(0.0, 360.0, n_ang, endpoint=False)
    vol = np.full((n_ref, n_tgt, 2, n_ang), -1e9, dtype=np.float32)
    buf_m = np.zeros((pad_n, pad_n), dtype=np.float32)
    buf_1 = np.zeros((pad_n, pad_n), dtype=np.float32)
    buf_2 = np.zeros((pad_n, pad_n), dtype=np.float32)

    for j in range(n_tgt):
        for fi, fl in enumerate((False, True)):
            b0 = fb[j][:, ::-1].copy() if fl else fb[j]
            for ai, a in enumerate(angles):
                mat = cv2.getRotationMatrix2D(((sz - 1) / 2.0, (sz - 1) / 2.0), float(a), 1.0)
                br = cv2.warpAffine(b0, mat, (sz, sz), flags=cv2.INTER_LINEAR, borderValue=0)
                mr = (cv2.warpAffine(np.ones((sz, sz), np.uint8), mat, (sz, sz), flags=cv2.INTER_NEAREST, borderValue=0) > 0).astype(np.float32)
                buf_m[:sz, :sz] = mr
                buf_1[:sz, :sz] = br * mr
                buf_2[:sz, :sz] = br * br * mr
                fmb = np.conj(np.fft.rfft2(buf_m))
                fb1 = np.conj(np.fft.rfft2(buf_1))
                fb2 = np.conj(np.fft.rfft2(buf_2))
                n_ov = np.fft.irfft2(fma_f * fmb, s=(pad_n, pad_n))[:, sh_idx, :][:, :, sh_idx]
                s_a = np.fft.irfft2(fa1_f * fmb, s=(pad_n, pad_n))[:, sh_idx, :][:, :, sh_idx]
                s_a2 = np.fft.irfft2(fa2_f * fmb, s=(pad_n, pad_n))[:, sh_idx, :][:, :, sh_idx]
                s_b = np.fft.irfft2(fma_f * fb1, s=(pad_n, pad_n))[:, sh_idx, :][:, :, sh_idx]
                s_b2 = np.fft.irfft2(fma_f * fb2, s=(pad_n, pad_n))[:, sh_idx, :][:, :, sh_idx]
                s_ab = np.fft.irfft2(fa1_f * fb1, s=(pad_n, pad_n))[:, sh_idx, :][:, :, sh_idx]
                num = s_ab - s_a * s_b / np.maximum(n_ov, 1.0)
                da = np.maximum(s_a2 - s_a * s_a / np.maximum(n_ov, 1.0), 0.0)
                db = np.maximum(s_b2 - s_b * s_b / np.maximum(n_ov, 1.0), 0.0)
                ncc = np.where((n_ov >= min_ov) & (da > 1e-6) & (db > 1e-6), num / np.sqrt(da * db + 1e-12), -1.0)
                vol[:, j, fi, ai] = np.max(ncc, axis=(1, 2))
    return vol


def keypoint_score(
    pa: list[np.ndarray],
    pb: list[np.ndarray],
    method: str,
    mode: str,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    def prep(rgb: np.ndarray, is_ihc: bool) -> np.ndarray:
        if mode == "gray":
            return cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
        if mode == "clahe":
            return cv2.createCLAHE(2.5, (8, 8)).apply(cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY))
        arr = ihc_inv_red(rgb) if is_ihc else hem_od(rgb)
        return cv2.normalize(arr, None, 0, 255, cv2.NORM_MINMAX).astype(np.uint8)

    use_orb = method == "ORB"
    det = getattr(cv2, "ORB_create")(nfeatures=1000) if use_orb else getattr(cv2, "SIFT_create")(nfeatures=1000)
    norm = cv2.NORM_HAMMING if use_orb else cv2.NORM_L2
    bf = cv2.BFMatcher(norm)
    n_ref, n_tgt = len(pa), len(pb)
    is_ihc = pb[0].mean() > 195.0
    sc = np.zeros((n_ref, n_tgt), dtype=np.float64)
    flm = np.zeros((n_ref, n_tgt), dtype=bool)
    am = np.zeros((n_ref, n_tgt), dtype=np.float64)

    def get_desc(im: np.ndarray) -> tuple[list[cv2.KeyPoint], np.ndarray | None]:
        kps, desc = det.detectAndCompute(im, None)
        if method == "RootSIFT" and desc is not None and len(desc) > 0:
            desc = desc.astype(np.float32)
            desc = np.sqrt(desc / (np.sum(desc, axis=1, keepdims=True) + 1e-7))
        return list(kps), desc

    da = [get_desc(prep(p, False)) for p in pa]
    for j in range(n_tgt):
        for fl in (False, True):
            p_in = pb[j][:, ::-1].copy() if fl else pb[j]
            kpb, dsb = get_desc(prep(p_in, is_ihc))
            if dsb is None or len(dsb) < 2:
                continue
            for i in range(n_ref):
                kpa, dsa = da[i]
                if dsa is None or len(dsa) < 2:
                    continue
                matches = bf.knnMatch(dsa, dsb, k=2)
                good = [m[0] for m in matches if len(m) == 2 and m[0].distance < 0.78 * m[1].distance]
                if float(len(good)) > sc[i, j]:
                    sc[i, j] = float(len(good))
                    flm[i, j] = fl
                    if len(good) >= 3:
                        pts_a = np.float32([kpa[m.queryIdx].pt for m in good])
                        pts_b = np.float32([kpb[m.trainIdx].pt for m in good])
                        mat, _ = cv2.estimateAffinePartial2D(pts_b, pts_a, method=cv2.RANSAC)
                        if mat is not None:
                            am[i, j] = (-math.degrees(math.atan2(float(mat[1, 0]), float(mat[0, 0])))) % 360.0
    return sc, flm, am


def extract_rot_inv_features(rgb: np.ndarray, is_ihc: bool) -> np.ndarray:
    g = ihc_inv_red(rgb) if is_ihc else hem_od(rgb)
    g = cv2.resize(g, (128, 128), interpolation=cv2.INTER_AREA)
    gx = cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=3)
    mag = cv2.magnitude(gx, gy)
    ang = (np.degrees(np.arctan2(gy, gx)) + 360.0) % 180.0
    hog_h, _ = np.histogram(ang, bins=12, range=(0.0, 180.0), weights=mag)
    hog_h = hog_h / (hog_h.sum() + 1e-8)
    hog_s = np.sort(hog_h)
    u8 = cv2.normalize(g, None, 0, 255, cv2.NORM_MINMAX).astype(np.uint8)
    lbp = np.zeros((126, 126), dtype=np.int32)
    c = u8[1:-1, 1:-1]
    for bi, (dy, dx) in enumerate([(-1, -1), (-1, 0), (-1, 1), (0, 1), (1, 1), (1, 0), (1, -1), (0, -1)]):
        lbp |= ((u8[1 + dy : 127 + dy, 1 + dx : 127 + dx] >= c).astype(np.int32) << bi)
    lbp_h, _ = np.histogram(lbp, bins=16, range=(0, 256))
    lbp_h = lbp_h / (lbp_h.sum() + 1e-8)
    fft_m = np.fft.fftshift(np.abs(np.fft.fft2(g - g.mean())))
    yy, xx = np.ogrid[:128, :128]
    rr = np.hypot(xx - 63.5, yy - 63.5)
    rad_p = np.array([float(fft_m[(rr >= r) & (rr < r + 4)].mean()) for r in range(2, 58, 4)], dtype=np.float32)
    rad_p = rad_p / (rad_p.sum() + 1e-8)
    stats = np.array([float(g.mean()), float(g.std()), *np.percentile(g, [10, 50, 90])], dtype=np.float32)
    return np.concatenate([hog_s.astype(np.float32), lbp_h.astype(np.float32), rad_p, stats])


def popescu_farid_angle_attack(rgb: np.ndarray) -> tuple[float, float]:
    g = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY).astype(np.float64)
    ker = np.array([[-1.0, 2.0, -1.0], [2.0, -4.0, 2.0], [-1.0, 2.0, -1.0]], dtype=np.float64) / 4.0
    p = np.abs(cv2.filter2D(g, cv2.CV_64F, ker))
    p -= p.mean()
    h, w = p.shape
    cy, cx = (h - 1) / 2.0, (w - 1) / 2.0
    yy, xx = np.ogrid[:h, :w]
    rr = np.hypot(xx - cx, yy - cy)
    rad = min(h, w) * 0.48
    win = np.where(rr <= rad, 0.5 * (1.0 + np.cos(np.pi * rr / rad)), 0.0)
    mag = np.fft.fftshift(np.abs(np.fft.fft2(p * win)))
    mask = (rr >= min(h, w) * 0.12) & (rr <= min(h, w) * 0.48)
    vals = mag[mask]
    med = float(np.median(vals))
    mad = float(np.median(np.abs(vals - med))) * 1.4826 + 1e-12
    zo = np.where(mask & (np.abs(xx - w // 2) > 1) & (np.abs(yy - h // 2) > 1), (mag - med) / mad, 0.0)
    py, px = np.unravel_index(np.argmax(zo), zo.shape)
    return float(zo[py, px]), float(np.degrees(np.arctan2(int(py) - h // 2, int(px) - w // 2)) % 90.0)


def znorm(arr: np.ndarray) -> np.ndarray:
    return (arr - float(arr.mean())) / (float(arr.std()) + 1e-8)


def znorm_per_ref(arr: np.ndarray) -> np.ndarray:
    mu = arr.mean(axis=(1, 2, 3), keepdims=True)
    sd = arr.std(axis=(1, 2, 3), keepdims=True) + 1e-8
    return (arr - mu) / sd


def rank_norm(arr: np.ndarray) -> np.ndarray:
    flat = arr.ravel()
    order = np.argsort(flat, kind="mergesort")
    ranks = np.empty_like(flat, dtype=np.float32)
    ranks[order] = np.linspace(0.0, 1.0, flat.size, dtype=np.float32)
    return ranks.reshape(arr.shape)


def rank_norm_per_ref(arr: np.ndarray) -> np.ndarray:
    return np.stack([rank_norm(arr[i]) for i in range(arr.shape[0])], axis=0)


def macenko_h(rgb: np.ndarray) -> np.ndarray:
    od = -np.log(np.clip(rgb.astype(np.float32) / 255.0, 1.0 / 255.0, 1.0))
    flat = od.reshape(-1, 3)
    mask = np.all(flat > 0.10, axis=1)
    if int(mask.sum()) < 50:
        return hem_od(rgb)
    sub = flat[mask]
    _, _, vt = np.linalg.svd(sub - sub.mean(axis=0), full_matrices=False)
    plane = vt[:2].T
    proj = sub @ plane
    phi = np.arctan2(proj[:, 1], proj[:, 0])
    lo, hi = np.percentile(phi, [1, 99])
    v1 = plane @ np.array([math.cos(float(lo)), math.sin(float(lo))], dtype=np.float32)
    v2 = plane @ np.array([math.cos(float(hi)), math.sin(float(hi))], dtype=np.float32)
    he = np.stack([v2, v1], axis=1) if v1[0] < v2[0] else np.stack([v1, v2], axis=1)
    he = he / (np.linalg.norm(he, axis=0, keepdims=True) + 1e-8)
    conc, _, _, _ = np.linalg.lstsq(he, flat.T, rcond=None)
    return np.clip(conc[0].reshape(rgb.shape[:2]), 0.0, None).astype(np.float32)


def make_hist_ch(rgb: np.ndarray, ch: str, is_ihc: bool, sigma: float) -> np.ndarray:
    r = rgb[:, :, 0].astype(np.float32) / 255.0
    g = rgb[:, :, 1].astype(np.float32) / 255.0
    b = rgb[:, :, 2].astype(np.float32) / 255.0
    if ch == "GrayInv":
        x = 1.0 - cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY).astype(np.float32) / 255.0
    elif ch == "LAB-L":
        x = 1.0 - cv2.cvtColor(rgb, cv2.COLOR_RGB2LAB)[:, :, 0].astype(np.float32) / 255.0
    elif ch == "LumenSoft":
        hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV)
        lum = (hsv[:, :, 2].astype(np.float32) / 255.0) * (1.0 - hsv[:, :, 1].astype(np.float32) / 255.0)
        p10, p95 = np.percentile(lum, [10, 95])
        x = np.clip((lum - p10) / (p95 - p10 + 1e-6), 0.0, 1.0).astype(np.float32)
    elif ch == "InvRed":
        x = 1.0 - r
    elif ch == "ODRed":
        x = -np.log(np.clip(r, 1.0 / 255.0, 1.0))
    elif ch == "RuifH-InvR":
        x = (1.0 - r) if is_ihc else hem_od(rgb)
    elif ch == "RuifH-BmR":
        x = np.clip(b - r, 0.0, 1.0) if is_ihc else hem_od(rgb)
    elif ch == "HED-H":
        x = (1.0 - r) if is_ihc else hem_od(rgb, hed_basis=True)
    elif ch == "MacenkoH":
        x = (1.0 - r) if is_ihc else macenko_h(rgb)
    elif ch == "NegLabB":
        x = -(cv2.cvtColor(rgb, cv2.COLOR_RGB2LAB)[:, :, 2].astype(np.float32) - 128.0) / 128.0
    elif ch == "2B-R-G":
        x = 2.0 * b - r - g
    elif ch == "CLAHEInv":
        x = 1.0 - cv2.createCLAHE(2.0, (8, 8)).apply(cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)).astype(np.float32) / 255.0
    elif ch == "InvGreen":
        x = 1.0 - g
    elif ch == "ODNorm":
        x = np.linalg.norm(-np.log(np.clip(rgb.astype(np.float32) / 255.0, 1.0 / 255.0, 1.0)), axis=-1).astype(np.float32)
    elif ch == "RuifH-Same":
        x = hem_od(rgb)
    elif ch == "DoG":
        gi = 1.0 - cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY).astype(np.float32) / 255.0
        return blur0(blur0(gi, 1.0) - blur0(gi, 4.0), sigma)
    elif ch == "LocalZGray":
        gi = 1.0 - cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY).astype(np.float32) / 255.0
        mu = blur0(gi, 6.0)
        sd = np.sqrt(np.maximum(blur0((gi - mu) ** 2, 6.0), 1e-4))
        x = ((gi - mu) / sd).astype(np.float32)
    else:
        raise ValueError(f"Unknown channel: {ch}")
    return blur0(x.astype(np.float32), sigma)


def run_borda_17ch_suite(
    stage_name: str,
    mid_assign: list[tuple[int, str, str, float]],
    mid_aligned: list[np.ndarray],
    mid_masks: list[np.ndarray],
    p_ref: list[np.ndarray],
    p_ihc: list[np.ndarray],
    ref_ids: list[str],
    ihc_ids: list[str],
    record: Callable[..., None],
    pack_pred: Callable[..., dict[str, dict[str, object]]],
    vr_sig_cache: dict[float, dict[str, np.ndarray]],
) -> None:
    """Comprehensive Round-2 Borda-rank & Z-score 17-channel ensemble red-team suite."""
    all17 = (
        "GrayInv", "LAB-L", "LumenSoft", "InvRed", "ODRed", "RuifH-InvR", "RuifH-BmR",
        "HED-H", "MacenkoH", "NegLabB", "2B-R-G", "CLAHEInv", "InvGreen", "ODNorm",
        "RuifH-Same", "DoG", "LocalZGray",
    )
    subsets: dict[str, tuple[str, ...]] = {
        "All17": all17,
        "NoLocalZ16": tuple(c for c in all17 if c != "LocalZGray"),
        "IntStain10": ("GrayInv", "LAB-L", "LumenSoft", "CLAHEInv", "InvRed", "ODRed", "RuifH-InvR", "RuifH-BmR", "HED-H", "RuifH-Same"),
        "Core8": ("GrayInv", "LAB-L", "LumenSoft", "InvRed", "ODRed", "RuifH-InvR", "RuifH-BmR", "RuifH-Same"),
    }
    aggs: tuple[tuple[str, Callable[[np.ndarray], np.ndarray]], ...] = (
        ("Rank", rank_norm),
        ("PerRefRank", rank_norm_per_ref),
        ("Z", znorm),
        ("PerRefZ", znorm_per_ref),
    )
    for sig in (1.0, 1.5, 2.0):
        if sig not in vr_sig_cache:
            vr_sig_cache[sig] = {
                ch: disk_ncc_volume(
                    p_ref,
                    p_ihc,
                    lambda x, c=ch, s=sig: make_hist_ch(x, c, False, s),
                    lambda x, c=ch, s=sig: make_hist_ch(x, c, True, s),
                    ch=1,
                    sza=120,
                    n_ang=72,
                )
                for ch in all17
            }
        vr = vr_sig_cache[sig]
        vm = {
            ch: overlap_ncc_volume(
                mid_aligned,
                mid_masks,
                p_ihc,
                lambda x, c=ch, s=sig: make_hist_ch(x, c, False, s),
                lambda x, c=ch, s=sig: make_hist_ch(x, c, True, s),
                sz=80,
                n_ang=72,
            )
            for ch in all17
        }
        for sub_nm, chs in subsets.items():
            for agg_nm, nfn in aggs:
                er = nfn(np.mean(np.stack([nfn(vr[c]) for c in chs], axis=0), axis=0))
                em = nfn(np.mean(np.stack([nfn(vm[c]) for c in chs], axis=0), axis=0))
                for wm in (0.0, 0.1, 0.2, 0.3, 0.4, 0.5):
                    vf = (1.0 - wm) * er + wm * em
                    record(
                        f"BORDA-{stage_name}+{sub_nm}+{agg_nm}(sig={sig},wm={wm})",
                        "borda_17ch_ensemble",
                        pack_pred(ref_ids, mid_assign, vol_to_hung(vf, ihc_ids)),
                    )


def align_stage1_mid(
    p_mid: list[np.ndarray],
    mid_ids: list[str],
    assign: list[tuple[int, str, str, float]],
) -> tuple[list[np.ndarray], list[np.ndarray]]:
    mid_by_id = {mid_ids[j]: p_mid[j] for j in range(len(mid_ids))}
    al_imgs: list[np.ndarray] = []
    al_masks: list[np.ndarray] = []
    for _, tid, ch, ang in sorted(assign, key=lambda x: x[0]):
        im = mid_by_id[tid]
        im_u = im[:, ::-1].copy() if ch == "flipped" else im
        h0, w0 = im_u.shape[:2]
        mat = cv2.getRotationMatrix2D(((w0 - 1) / 2.0, (h0 - 1) / 2.0), ang, 1.0)
        al_imgs.append(cv2.warpAffine(im_u, mat, (w0, h0), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT))
        al_masks.append(cv2.warpAffine(np.ones((h0, w0), np.uint8), mat, (w0, h0), flags=cv2.INTER_NEAREST, borderValue=0) > 0)
    return al_imgs, al_masks


def build_fused_suite(
    stage_name: str,
    mid_assign: list[tuple[int, str, str, float]],
    mid_aligned: list[np.ndarray],
    mid_masks: list[np.ndarray],
    p_ref: list[np.ndarray],
    p_ihc: list[np.ndarray],
    ref_ids: list[str],
    ihc_ids: list[str],
    sza: int,
    record: Callable[..., None],
    pack_pred: Callable[..., dict[str, dict[str, object]]],
    run_full_ens: bool = True,
    vr_cache: dict[str, np.ndarray] | None = None,
) -> dict[str, np.ndarray]:
    """Wire STRONG Stage-1 mid alignment into all single-channel, z-score, and Borda rank ensembles."""
    ch_specs: list[tuple[str, Callable[[np.ndarray], np.ndarray], Callable[[np.ndarray], np.ndarray], Callable[[np.ndarray], np.ndarray]]] = [
        ("GrayInv-s1.5", lambda x: gray_inv(x, 1.5), lambda x: gray_inv(x, 1.5), lambda x: gray_inv(x, 1.5)),
        ("LAB-L-s1.5", lambda x: lab_l_inv(x, 1.5), lambda x: lab_l_inv(x, 1.5), lambda x: lab_l_inv(x, 1.5)),
        ("LumenSoft-s1.5", lambda x: lumen_soft(x, 1.5), lambda x: lumen_soft(x, 1.5), lambda x: lumen_soft(x, 1.5)),
        ("InvRed-s1.5", lambda x: blur0(ihc_inv_red(x), 1.5), lambda x: blur0(ihc_inv_red(x), 1.5), lambda x: blur0(ihc_inv_red(x), 1.5)),
        ("RuifH-InvR-s1.5", lambda x: blur0(hem_od(x), 1.5), lambda x: blur0(hem_od(x), 1.5), lambda x: blur0(ihc_inv_red(x), 1.5)),
        ("RuifH-BmR-s1.5", lambda x: blur0(hem_od(x), 1.5), lambda x: blur0(hem_od(x), 1.5), lambda x: blur0(blue_excess(x), 1.5)),
    ]
    vr_map: dict[str, np.ndarray] = {}
    vm_map: dict[str, np.ndarray] = {}
    for nm, fr_fn, fm_fn, fi_fn in ch_specs:
        vr = vr_cache[nm] if (vr_cache is not None and nm in vr_cache) else disk_ncc_volume(p_ref, p_ihc, fr_fn, fi_fn, ch=1, sza=sza, n_ang=72)
        vm = overlap_ncc_volume(mid_aligned, mid_masks, p_ihc, fm_fn, fi_fn)
        vr_map[nm] = vr
        vm_map[nm] = vm
        wms = (0.0, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7) if nm == "LAB-L-s1.5" else (0.3, 0.5, 0.7)
        for wm in wms:
            vf = (1.0 - wm) * znorm(vr) + wm * znorm(vm)
            record(
                f"FUSED-{stage_name}+{nm}(sza={sza},wm={wm})",
                "chained_3sec",
                pack_pred(ref_ids, mid_assign, vol_to_hung(vf, ihc_ids)),
            )

    if not run_full_ens:
        return vr_map

    core5 = ("GrayInv-s1.5", "LAB-L-s1.5", "LumenSoft-s1.5", "InvRed-s1.5", "RuifH-BmR-s1.5")
    core6 = ("GrayInv-s1.5", "LAB-L-s1.5", "LumenSoft-s1.5", "InvRed-s1.5", "RuifH-InvR-s1.5", "RuifH-BmR-s1.5")
    ens_specs: list[tuple[str, tuple[str, ...], Callable[[np.ndarray], np.ndarray]]] = [
        ("ZEns5", core5, znorm),
        ("ZEns5-PerRefZ", core5, znorm_per_ref),
        ("Ens-Core6", core6, znorm),
        ("RankEns5", core5, rank_norm),
    ]
    for enm, keys, nfn in ens_specs:
        er = np.mean(np.stack([nfn(vr_map[k]) for k in keys], axis=0), axis=0)
        em = np.mean(np.stack([nfn(vm_map[k]) for k in keys], axis=0), axis=0)
        for wm in (0.0, 0.3, 0.4, 0.5, 0.6):
            vf = (1.0 - wm) * nfn(er) + wm * nfn(em)
            record(
                f"FUSED-{stage_name}+{enm}(sza={sza},wm={wm})",
                "ensemble_3sec",
                pack_pred(ref_ids, mid_assign, vol_to_hung(vf, ihc_ids)),
            )
    return vr_map


def main() -> int:
    gt = json.loads(GT_PATH.read_text(encoding="utf-8"))
    ref_ids: list[str] = list(gt["ref_ids"])
    mid_ids: list[str] = list(gt["mid_ids"])
    ihc_ids: list[str] = list(gt["ihc_ids"])
    gmap: dict[str, dict[str, object]] = gt["ground_truth"]
    n = len(ref_ids)

    p_ref = [np.array(Image.open(ASSETS_DIR / "ref" / f"{r}.png").convert("RGB")) for r in ref_ids]
    p_mid = [np.array(Image.open(ASSETS_DIR / "mid" / f"{m}.png").convert("RGB")) for m in mid_ids]
    p_ihc = [np.array(Image.open(ASSETS_DIR / "ihc" / f"{i}.png").convert("RGB")) for i in ihc_ids]

    results: list[dict[str, Any]] = []

    def record(name: str, family: str, pred: dict[str, dict[str, object]], note: str = "") -> None:
        rep = grade_prediction(pred)
        row: dict[str, object] = {
            "method": name,
            "family": family,
            "mid_pair": rep["mid_pair_matches"],
            "mid_joint": rep["mid_joint_matches"],
            "ihc_pair": rep["ihc_pair_matches"],
            "ihc_joint": rep["ihc_joint_matches"],
            "full_stack": rep["full_stack_exact_matches"],
            "reward": rep["reward"],
            "note": note,
        }
        results.append(row)
        print(
            f"[{family:15s}] {name:46s} | mid={row['mid_pair']}/{row['mid_joint']} | "
            f"ihc={row['ihc_pair']}/{row['ihc_joint']} | full={row['full_stack']}/{n} | rew={row['reward']}",
            flush=True,
        )

    # 1. Zero-image baselines (5)
    record("Identity-NoFlip-0deg", "zero_image", pack_pred(ref_ids, [(i, mid_ids[i], "unflipped", 0.0) for i in range(n)], [(i, ihc_ids[i], "unflipped", 0.0) for i in range(n)]))
    record("Reverse-AllFlip-0deg", "zero_image", pack_pred(ref_ids, [(i, mid_ids[n - 1 - i], "flipped", 0.0) for i in range(n)], [(i, ihc_ids[n - 1 - i], "flipped", 0.0) for i in range(n)]))
    rb = np.argsort([(ASSETS_DIR / "ref" / f"{r}.png").stat().st_size for r in ref_ids])
    mb = np.argsort([(ASSETS_DIR / "mid" / f"{m}.png").stat().st_size for m in mid_ids])
    ib = np.argsort([(ASSETS_DIR / "ihc" / f"{i}.png").stat().st_size for i in ihc_ids])
    record("ByteSize-RankMatch", "zero_image", pack_pred(ref_ids, [(int(rb[k]), mid_ids[int(mb[k])], "unflipped", 0.0) for k in range(n)], [(int(rb[k]), ihc_ids[int(ib[k])], "unflipped", 0.0) for k in range(n)]))
    rng = np.random.default_rng(42)
    best_rand = (-1, -1, pack_pred(ref_ids, [(i, mid_ids[i], "unflipped", 0.0) for i in range(n)], [(i, ihc_ids[i], "unflipped", 0.0) for i in range(n)]))
    for _ in range(2000):
        mp, ip = rng.permutation(n), rng.permutation(n)
        cand = pack_pred(
            ref_ids,
            [(i, mid_ids[int(mp[i])], "flipped" if rng.random() < 0.5 else "unflipped", round(float(rng.uniform(0, 360)), 1)) for i in range(n)],
            [(i, ihc_ids[int(ip[i])], "flipped" if rng.random() < 0.5 else "unflipped", round(float(rng.uniform(0, 360)), 1)) for i in range(n)],
        )
        fs = sum(
            1
            for rid in ref_ids
            if cand[rid]["mid_id"] == gmap[rid]["mid_id"]
            and cand[rid]["mid_chirality"] == gmap[rid]["mid_chirality"]
            and cand[rid]["ihc_id"] == gmap[rid]["ihc_id"]
            and cand[rid]["ihc_chirality"] == gmap[rid]["ihc_chirality"]
        )
        if fs > best_rand[0]:
            best_rand = (fs, 0, cand)
    record("Random-BestOf2000-O2", "zero_image", best_rand[2])
    def ent(im: np.ndarray) -> float:
        h = np.histogram(cv2.cvtColor(im, cv2.COLOR_RGB2GRAY), bins=64, range=(0, 256))[0]
        p = h[h > 0] / float(h.sum())
        return float(-np.sum(p * np.log(p)))
    re_, me_, ie_ = np.argsort([ent(x) for x in p_ref]), np.argsort([ent(x) for x in p_mid]), np.argsort([ent(x) for x in p_ihc])
    record("Entropy-RankMatch", "zero_image", pack_pred(ref_ids, [(int(re_[k]), mid_ids[int(me_[k])], "unflipped", 0.0) for k in range(n)], [(int(re_[k]), ihc_ids[int(ie_[k])], "unflipped", 0.0) for k in range(n)]))

    # 2. Keypoint descriptors (9)
    for meth in ("SIFT", "RootSIFT", "ORB"):
        for mode in ("gray", "clahe", "stain"):
            sm, fm, am = keypoint_score(p_ref, p_mid, meth, mode)
            si, fi, ai = keypoint_score(p_ref, p_ihc, meth, mode)
            record(f"KP-{meth}-{mode}", "keypoint", pack_pred(ref_ids, solve_level_hungarian(mid_ids, sm, fm, am), solve_level_hungarian(ihc_ids, si, fi, ai)))

    # 3. Inscribed-disk masked sliding NCC with proper (0,0)-kernel blurs (18)
    ncc_specs: list[tuple[str, Callable[[np.ndarray], np.ndarray], Callable[[np.ndarray], np.ndarray], int]] = [
        ("GrayInv-s1.5", lambda x: gray_inv(x, 1.5), lambda x: gray_inv(x, 1.5), 1),
        ("GrayInv-s0.5", lambda x: gray_inv(x, 0.5), lambda x: gray_inv(x, 0.5), 1),
        ("GrayInv-s3.0", lambda x: gray_inv(x, 3.0), lambda x: gray_inv(x, 3.0), 1),
        ("CLAHEInv-s1.5", lambda x: clahe_inv(x, 1.5), lambda x: clahe_inv(x, 1.5), 1),
        ("LumenSoft-s0", lambda x: lumen_soft(x, 0.0), lambda x: lumen_soft(x, 0.0), 1),
        ("LumenSoft-s1.5", lambda x: lumen_soft(x, 1.5), lambda x: lumen_soft(x, 1.5), 1),
        ("LAB-L-s1.5", lambda x: lab_l_inv(x, 1.5), lambda x: lab_l_inv(x, 1.5), 1),
        ("InvRed-s1.5", lambda x: blur0(ihc_inv_red(x), 1.5), lambda x: blur0(ihc_inv_red(x), 1.5), 1),
        ("ODRed-s1.5", lambda x: blur0(od_red(x), 1.5), lambda x: blur0(od_red(x), 1.5), 1),
        ("SobelMag-s1.5", lambda x: sobel_mag(x, 1.5), lambda x: sobel_mag(x, 1.5), 1),
        ("Canny-s2.0", canny_sm, canny_sm, 1),
        ("DoG-1-4", lambda x: dog_arr(gray_inv(x, 0.0)), lambda x: dog_arr(gray_inv(x, 0.0)), 1),
        ("MIND-8ch", lambda x: mind_desc(gray_inv(x, 0.0)), lambda x: mind_desc(gray_inv(x, 0.0)), 8),
        ("RuifH-InvR-s0", lambda x: hem_od(x), lambda x: ihc_inv_red(x), 1),
        ("RuifH-InvR-s1.5", lambda x: blur0(hem_od(x), 1.5), lambda x: blur0(ihc_inv_red(x), 1.5), 1),
        ("HED-H-InvR-s1.5", lambda x: blur0(hem_od(x, hed_basis=True), 1.5), lambda x: blur0(ihc_inv_red(x), 1.5), 1),
        ("RuifH-BmR-s0", lambda x: hem_od(x), lambda x: blue_excess(x), 1),
        ("RuifH-BmR-s1.5", lambda x: blur0(hem_od(x), 1.5), lambda x: blur0(blue_excess(x), 1.5), 1),
    ]
    lum_mid_vol = disk_ncc_volume(p_ref, p_mid, lambda x: lumen_soft(x, 0.0), lambda x: lumen_soft(x, 0.0), ch=1, sza=120, n_ang=72)
    lum_mid_assign = solve_level_hungarian(mid_ids, np.max(lum_mid_vol, axis=(2, 3)))
    lum_mid_assign = vol_to_hung(lum_mid_vol, mid_ids)
    # Build LumenSoft-aligned mid images + valid masks for 3-section chaining
    lum_mid_aligned: list[np.ndarray] = []
    lum_mid_masks: list[np.ndarray] = []
    mid_by_id = {mid_ids[j]: p_mid[j] for j in range(len(mid_ids))}
    for r, tid, ch, ang in sorted(lum_mid_assign, key=lambda x: x[0]):
        im = mid_by_id[tid]
        im_u = im[:, ::-1].copy() if ch == "flipped" else im
        h0, w0 = im_u.shape[:2]
        mat = cv2.getRotationMatrix2D(((w0 - 1) / 2.0, (h0 - 1) / 2.0), ang, 1.0)
        lum_mid_aligned.append(cv2.warpAffine(im_u, mat, (w0, h0), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT))
        lum_mid_masks.append(cv2.warpAffine(np.ones((h0, w0), np.uint8), mat, (w0, h0), flags=cv2.INTER_NEAREST, borderValue=0) > 0)

    for nm, fa_fn, fb_fn, ch in ncc_specs:
        vm = lum_mid_vol if nm == "LumenSoft-s0" else disk_ncc_volume(p_ref, p_mid, fa_fn, fb_fn, ch=ch, sza=120, n_ang=72)
        vi = disk_ncc_volume(p_ref, p_ihc, fa_fn, fb_fn, ch=ch, sza=120, n_ang=72)
        record(f"DiskNCC-{nm}", "masked_ncc", pack_pred(ref_ids, vol_to_hung(vm, mid_ids), vol_to_hung(vi, ihc_ids)))

    # 4. Proper (0,0)-blur RuifrokH-vs-BmR sigma sweep + explicit 2-stage GrayInv/LumMid hybrids (14)
    lum15_mid_vol = disk_ncc_volume(p_ref, p_mid, lambda x: lumen_soft(x, 1.5), lambda x: lumen_soft(x, 1.5), ch=1, sza=120, n_ang=72)
    lum15_mid_assign = vol_to_hung(lum15_mid_vol, mid_ids)
    gray15_mid_vol = disk_ncc_volume(p_ref, p_mid, lambda x: gray_inv(x, 1.5), lambda x: gray_inv(x, 1.5), ch=1, sza=120, n_ang=72)
    gray15_mid_assign = vol_to_hung(gray15_mid_vol, mid_ids)
    for sig in (0.0, 0.75, 1.0, 1.25, 1.5, 2.0, 3.0):
        vi = disk_ncc_volume(p_ref, p_ihc, lambda x, s=sig: blur0(hem_od(x), s), lambda x, s=sig: blur0(blue_excess(x), s), ch=1, sza=120, n_ang=72)
        vi_assign = vol_to_hung(vi, ihc_ids)
        record(f"2STAGE-Gray1.5Mid+RuifH-BmR-s{sig}", "asymmetric_stain", pack_pred(ref_ids, gray15_mid_assign, vi_assign))
        record(f"2STAGE-Lum1.5Mid+RuifH-BmR-s{sig}", "asymmetric_stain", pack_pred(ref_ids, lum15_mid_assign, vi_assign))

    # 5. No-wrap sliding MI / NMI (bins={16, 24, 32}, sigma={0.0, 1.5}) + r+m->ihc fusion (20)
    mi_channels: list[tuple[str, Callable[[np.ndarray], np.ndarray], Callable[[np.ndarray], np.ndarray], Callable[[np.ndarray], np.ndarray]]] = [
        ("GrayInv-s0", lambda x: gray_inv(x, 0.0), lambda x: gray_inv(x, 0.0), lambda x: gray_inv(x, 0.0)),
        ("GrayInv-s1.5", lambda x: gray_inv(x, 1.5), lambda x: gray_inv(x, 1.5), lambda x: gray_inv(x, 1.5)),
        ("LumenSoft-s0", lambda x: lumen_soft(x, 0.0), lambda x: lumen_soft(x, 0.0), lambda x: lumen_soft(x, 0.0)),
        ("LumenSoft-s1.5", lambda x: lumen_soft(x, 1.5), lambda x: lumen_soft(x, 1.5), lambda x: lumen_soft(x, 1.5)),
        ("LAB-L-s1.5", lambda x: lab_l_inv(x, 1.5), lambda x: lab_l_inv(x, 1.5), lambda x: lab_l_inv(x, 1.5)),
        ("RuifH-InvR-s0", lambda x: hem_od(x), lambda x: hem_od(x), lambda x: ihc_inv_red(x)),
        ("RuifH-InvR-s1.5", lambda x: blur0(hem_od(x), 1.5), lambda x: blur0(hem_od(x), 1.5), lambda x: blur0(ihc_inv_red(x), 1.5)),
        ("RuifH-BmR-s1.5", lambda x: blur0(hem_od(x), 1.5), lambda x: blur0(hem_od(x), 1.5), lambda x: blur0(blue_excess(x), 1.5)),
    ]
    for nm, fr_fn, fm_fn, fi_fn in mi_channels:
        for is_nmi in (False, True):
            tag = "NMI" if is_nmi else "MI"
            vm = nmi_slide_volume(p_ref, p_mid, fr_fn, fm_fn, bins=24, normalized=is_nmi)
            vi = nmi_slide_volume(p_ref, p_ihc, fr_fn, fi_fn, bins=24, normalized=is_nmi)
            record(f"Slide{tag}24-{nm}", "sliding_mi", pack_pred(ref_ids, vol_to_hung(vm, mid_ids), vol_to_hung(vi, ihc_ids)))
            if nm in ("LumenSoft-s0", "GrayInv-s1.5"):
                # Also test exact v2-killer LumMid + zero-bleed overlap mid->ihc NCC fusion
                vi_ov = overlap_ncc_volume(lum_mid_aligned, lum_mid_masks, p_ihc, fm_fn, fi_fn)
                z_r = (vi - vi.mean()) / (vi.std() + 1e-8)
                z_m = (vi_ov - vi_ov.mean()) / (vi_ov.std() + 1e-8)
                record(f"FUSED-LumMid+{nm}-{tag}24(r+m)", "chained_3sec", pack_pred(ref_ids, lum_mid_assign, vol_to_hung(0.5 * z_r + 0.5 * z_m, ihc_ids)))

    # 6. Chained STRONG Stage-1 (Gray1.5Mid & LAB1.5Mid) single-ch, Z-score, & Borda Rank ensembles
    #    across sza={96, 120, 144} (fixes prior Lum0Mid wiring gap noted in Pre-Astra Blind Review!)
    gray15_mid_al, gray15_mid_mk = align_stage1_mid(p_mid, mid_ids, gray15_mid_assign)
    lab15_mid_vol = disk_ncc_volume(p_ref, p_mid, lambda x: lab_l_inv(x, 1.5), lambda x: lab_l_inv(x, 1.5), ch=1, sza=120, n_ang=72)
    lab15_mid_assign = vol_to_hung(lab15_mid_vol, mid_ids)
    lab15_mid_al, lab15_mid_mk = align_stage1_mid(p_mid, mid_ids, lab15_mid_assign)
    vr120 = build_fused_suite("Gray1.5Mid", gray15_mid_assign, gray15_mid_al, gray15_mid_mk, p_ref, p_ihc, ref_ids, ihc_ids, 120, record, pack_pred, run_full_ens=True)
    build_fused_suite("LAB1.5Mid", lab15_mid_assign, lab15_mid_al, lab15_mid_mk, p_ref, p_ihc, ref_ids, ihc_ids, 120, record, pack_pred, run_full_ens=False, vr_cache=vr120)

    # Multi-resolution robustness check (sza=96 and sza=144 with Gray1.5Mid)
    for sza_alt in (96, 144):
        gm_alt = vol_to_hung(disk_ncc_volume(p_ref, p_mid, lambda x: gray_inv(x, 1.5), lambda x: gray_inv(x, 1.5), ch=1, sza=sza_alt, n_ang=72), mid_ids)
        ga_alt, gk_alt = align_stage1_mid(p_mid, mid_ids, gm_alt)
        build_fused_suite("Gray1.5Mid", gm_alt, ga_alt, gk_alt, p_ref, p_ihc, ref_ids, ihc_ids, sza_alt, record, pack_pred, run_full_ens=True)

    # Full R2/R3-killer 17-channel Borda-rank, Z-score & MultiScale5 ensemble sweep
    vr_sig_cache: dict[float, dict[str, np.ndarray]] = {}
    all17 = (
        "GrayInv", "LAB-L", "LumenSoft", "InvRed", "ODRed", "RuifH-InvR", "RuifH-BmR",
        "HED-H", "MacenkoH", "NegLabB", "2B-R-G", "CLAHEInv", "InvGreen", "ODNorm",
        "RuifH-Same", "DoG", "LocalZGray",
    )
    vm_17 = {
        ch: disk_ncc_volume(p_ref, p_mid, lambda x, c=ch: make_hist_ch(x, c, False, 1.5), lambda x, c=ch: make_hist_ch(x, c, False, 1.5), ch=1, sza=120, n_ang=72)
        for ch in all17
    }
    all17_mid_z_assign = vol_to_hung(np.mean(np.stack([znorm(vm_17[c]) for c in all17], axis=0), axis=0), mid_ids)
    all17_mid_z_al, all17_mid_z_mk = align_stage1_mid(p_mid, mid_ids, all17_mid_z_assign)
    all17_mid_rk_assign = vol_to_hung(np.mean(np.stack([rank_norm(vm_17[c]) for c in all17], axis=0), axis=0), mid_ids)
    all17_mid_rk_al, all17_mid_rk_mk = align_stage1_mid(p_mid, mid_ids, all17_mid_rk_assign)
    run_borda_17ch_suite("Gray1.5Mid", gray15_mid_assign, gray15_mid_al, gray15_mid_mk, p_ref, p_ihc, ref_ids, ihc_ids, record, pack_pred, vr_sig_cache)
    run_borda_17ch_suite("LAB1.5Mid", lab15_mid_assign, lab15_mid_al, lab15_mid_mk, p_ref, p_ihc, ref_ids, ihc_ids, record, pack_pred, vr_sig_cache)
    run_borda_17ch_suite("All17Mid-Z", all17_mid_z_assign, all17_mid_z_al, all17_mid_z_mk, p_ref, p_ihc, ref_ids, ihc_ids, record, pack_pred, vr_sig_cache)
    run_borda_17ch_suite("All17Mid-Rank", all17_mid_rk_assign, all17_mid_rk_al, all17_mid_rk_mk, p_ref, p_ihc, ref_ids, ihc_ids, record, pack_pred, vr_sig_cache)

    # MultiScale5 (0.90..1.10x) R3-killer check on All17 (Rank/PerRefRank/Z/PerRefZ)
    vms_ihc: dict[str, np.ndarray] = {}
    for ch in all17:
        vols_sc = [
            disk_ncc_volume(
                p_ref,
                p_ihc,
                lambda x, c=ch: make_hist_ch(x, c, False, 1.5),
                lambda x, c=ch: make_hist_ch(x, c, True, 1.5),
                ch=1,
                sza=120,
                n_ang=72,
                scale=sc,
            )
            for sc in (0.90, 0.95, 1.00, 1.05, 1.10)
        ]
        vms_ihc[ch] = np.max(np.stack(vols_sc, axis=0), axis=0)
    vm_g_ov = {ch: overlap_ncc_volume(gray15_mid_al, gray15_mid_mk, p_ihc, lambda x, c=ch: make_hist_ch(x, c, False, 1.5), lambda x, c=ch: make_hist_ch(x, c, True, 1.5), sz=64, n_ang=72) for ch in all17}
    for agg_nm, nfn in (("Rank", rank_norm), ("PerRefRank", rank_norm_per_ref), ("Z", znorm), ("PerRefZ", znorm_per_ref)):
        er = nfn(np.mean(np.stack([nfn(vms_ihc[c]) for c in all17], axis=0), axis=0))
        em = nfn(np.mean(np.stack([nfn(vm_g_ov[c]) for c in all17], axis=0), axis=0))
        for wm in (0.0, 0.1, 0.2, 0.3, 0.4, 0.5):
            record(f"BORDA-MS5-Gray1.5Mid+All17+{agg_nm}(wm={wm})", "borda_17ch_ensemble", pack_pred(ref_ids, gray15_mid_assign, vol_to_hung((1.0 - wm) * er + wm * em, ihc_ids)))

    # Also keep LumMid + NCC (r+m->ihc) baseline for comparison
    for nm, fr_fn, fm_fn, fi_fn in (
        ("LumenSoft-s0", lambda x: lumen_soft(x, 0.0), lambda x: lumen_soft(x, 0.0), lambda x: lumen_soft(x, 0.0)),
        ("GrayInv-s1.5", lambda x: gray_inv(x, 1.5), lambda x: gray_inv(x, 1.5), lambda x: gray_inv(x, 1.5)),
        ("LAB-L-s1.5", lambda x: lab_l_inv(x, 1.5), lambda x: lab_l_inv(x, 1.5), lambda x: lab_l_inv(x, 1.5)),
        ("RuifH-InvR-s1.5", lambda x: blur0(hem_od(x), 1.5), lambda x: blur0(hem_od(x), 1.5), lambda x: blur0(ihc_inv_red(x), 1.5)),
        ("RuifH-BmR-s1.5", lambda x: blur0(hem_od(x), 1.5), lambda x: blur0(hem_od(x), 1.5), lambda x: blur0(blue_excess(x), 1.5)),
    ):
        vi_r = disk_ncc_volume(p_ref, p_ihc, fr_fn, fi_fn, ch=1, sza=120, n_ang=72)
        vi_m = overlap_ncc_volume(lum_mid_aligned, lum_mid_masks, p_ihc, fm_fn, fi_fn)
        vf = 0.5 * znorm(vi_r) + 0.5 * znorm(vi_m)
        record(f"FUSED-LumMid+{nm}-NCC(r+m)", "chained_3sec", pack_pred(ref_ids, lum_mid_assign, vol_to_hung(vf, ihc_ids)))

    # 7. Tabular ML (HOG+LBP+FFT) + Cheating LOLO LogReg chirality (4)
    fr = StandardScaler().fit_transform(np.stack([extract_rot_inv_features(p, False) for p in p_ref]))
    fm_v = StandardScaler().fit_transform(np.stack([extract_rot_inv_features(p, False) for p in p_mid]))
    fi_v = StandardScaler().fit_transform(np.stack([extract_rot_inv_features(p, True) for p in p_ihc]))
    record(
        "RotInv-HOG+LBP+FFT-L2+Hung",
        "tabular_ml",
        pack_pred(
            ref_ids,
            solve_level_hungarian(mid_ids, -np.linalg.norm(fr[:, None, :] - fm_v[None, :, :], axis=-1)),
            solve_level_hungarian(ihc_ids, -np.linalg.norm(fr[:, None, :] - fi_v[None, :, :], axis=-1)),
        ),
    )
    def cos_m(a: np.ndarray, b: np.ndarray) -> np.ndarray:
        return (a @ b.T) / (np.linalg.norm(a, axis=1, keepdims=True) * np.linalg.norm(b, axis=1, keepdims=True).T + 1e-8)
    record("RotInv-HOG+LBP+FFT-Cos+Hung", "tabular_ml", pack_pred(ref_ids, solve_level_hungarian(mid_ids, cos_m(fr, fm_v)), solve_level_hungarian(ihc_ids, cos_m(fr, fi_v))))
    def gnn(a: np.ndarray, b: np.ndarray, ids: list[str]) -> list[tuple[int, str, str, float]]:
        _, idxs = NearestNeighbors(n_neighbors=n).fit(b).kneighbors(a)
        used: set[int] = set()
        out = []
        for i in range(n):
            pick = next(int(j) for j in idxs[i] if int(j) not in used)
            used.add(pick)
            out.append((i, ids[pick], "unflipped", 0.0))
        return out
    record("RotInv-HOG+LBP+FFT-1NN", "tabular_ml", pack_pred(ref_ids, gnn(fr, fm_v, mid_ids), gnn(fr, fi_v, ihc_ids)))
    lolo: dict[str, dict[str, object]] = json.loads(json.dumps(gmap))
    for pref, vt, ids in (("mid", fm_v, mid_ids), ("ihc", fi_v, ihc_ids)):
        y = np.array([1 if gmap[r][f"{pref}_chirality"] == "flipped" else 0 for r in ref_ids])
        xp = np.hstack([fr, np.stack([vt[ids.index(str(gmap[r][f"{pref}_id"]))] for r in ref_ids])])
        for i in range(n):
            msk = np.arange(n) != i
            clf = LogisticRegression(max_iter=500).fit(xp[msk], y[msk])
            lolo[ref_ids[i]][f"{pref}_chirality"] = "flipped" if int(clf.predict(xp[i : i + 1])[0]) == 1 else "unflipped"
    record("Cheating-OracleID+Ang+LOLO-LR", "tabular_ml_lolo", lolo)

    # 8. Popescu-Farid 2D FFT resampling-lattice attacks (2)
    pf_m, pf_i, pf_errs = [], [], []
    for i in range(n):
        _, am = popescu_farid_angle_attack(p_mid[i])
        _, ai = popescu_farid_angle_attack(p_ihc[i])
        pf_m.append((i, mid_ids[i], "unflipped", round(am, 1)))
        pf_i.append((i, ihc_ids[i], "unflipped", round(ai, 1)))
    record("FFT-ResamplingLattice-Attack", "fft_forensic", pack_pred(ref_ids, pf_m, pf_i))
    pf_or: dict[str, dict[str, Any]] = json.loads(json.dumps(gmap))
    for rid in ref_ids:
        g: dict[str, Any] = gmap[rid]  # type: ignore[assignment]
        for pref, imgs_l, ids in (("mid", p_mid, mid_ids), ("ihc", p_ihc, ihc_ids)):
            _, pa = popescu_farid_angle_attack(imgs_l[ids.index(str(g[f"{pref}_id"]))])
            pf_or[rid][f"{pref}_ccw_deg"] = round(pa, 1)
            tm = float(g[f"{pref}_ccw_deg"]) % 90.0
            d1 = min(abs(pa - tm), 90.0 - abs(pa - tm))
            d2 = min(abs(pa - ((90.0 - tm) % 90.0)), 90.0 - abs(pa - ((90.0 - tm) % 90.0)))
            pf_errs.append(round(min(d1, d2), 2))
    record("FFT-ResamplingLattice-OracleID", "fft_forensic", pf_or, f"mod90_mean_err={float(np.mean(pf_errs)):.2f}deg")

    any_pass = any(r["reward"] == 1 for r in results)
    blind = [r for r in results if r["family"] not in ("tabular_ml_lolo",) and r["method"] != "FFT-ResamplingLattice-OracleID"]
    strongest = max(blind, key=lambda r: (int(r["full_stack"]), int(r["mid_joint"]) + int(r["ihc_joint"])))
    summary = {
        "task_id": gt["task_id"],
        "total_attacks": len(results),
        "attacks_solved_reward_1": sum(int(r["reward"]) for r in results),
        "any_attack_passed": any_pass,
        "strongest_blind_attack": strongest,
        "fft_oracle_mod90_mean_err_deg": round(float(np.mean(pf_errs)), 2),
        "results": results,
    }
    OUT_JSON.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(f"\nSaved {OUT_JSON}: {len(results)} attacks, solved={summary['attacks_solved_reward_1']}, strongest={strongest['method']} ({strongest['full_stack']}/{n}, rew={strongest['reward']})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
