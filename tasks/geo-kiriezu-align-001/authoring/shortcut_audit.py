#!/usr/bin/env python3
"""Adversarial shortcut audit for geo-kiriezu-align-001.

Tests non-visual, statistical, spectral, descriptor, and multi-rotation template
matching attacks using optimal Hungarian bijection assignment (linear_sum_assignment).
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import cv2
import numpy as np
from scipy.optimize import linear_sum_assignment
from scipy.stats import skew, kurtosis


def hungarian_score(sim: np.ndarray, gt_idx: list[int]) -> tuple[int, int, float]:
    """Maximize total similarity over 10x10 bijection; return (hits, reward, mean_margin)."""
    row_ind, col_ind = linear_sum_assignment(-sim)
    hits = int(sum(1 for r, c in zip(row_ind, col_ind) if c == gt_idx[r]))
    reward = 1 if hits == len(gt_idx) else 0
    # Diagnostic: average (true_sim - best_wrong_sim) per row
    margins = []
    for r in range(sim.shape[0]):
        t = gt_idx[r]
        best_wrong = max(sim[r, c] for c in range(sim.shape[1]) if c != t)
        margins.append(float(sim[r, t] - best_wrong))
    return hits, reward, round(float(np.mean(margins)), 4)


def neg_abs_dist_matrix(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    a = np.asarray(a, dtype=np.float64)
    b = np.asarray(b, dtype=np.float64)
    if a.ndim == 1:
        a = a[:, None]
        b = b[:, None]
    # Standardize combined features so scales don't dominate
    comb = np.vstack([a, b])
    mu = comb.mean(axis=0)
    sd = comb.std(axis=0) + 1e-9
    an = (a - mu) / sd
    bn = (b - mu) / sd
    return -np.linalg.norm(an[:, None, :] - bn[None, :, :], axis=2)


def radial_fft_profile(img: np.ndarray, n_bins: int = 32) -> np.ndarray:
    f = img.astype(np.float64) - img.mean()
    win = np.outer(np.hanning(f.shape[0]), np.hanning(f.shape[1]))
    mag = np.log1p(np.abs(np.fft.fftshift(np.fft.fft2(f * win))))
    h, w = mag.shape
    yy, xx = np.ogrid[:h, :w]
    rr = np.hypot(yy - h / 2.0, xx - w / 2.0)
    rmax = min(h, w) / 2.0
    prof = np.zeros(n_bins, dtype=np.float64)
    edges = np.linspace(1.0, rmax, n_bins + 1)
    for i in range(n_bins):
        m = (rr >= edges[i]) & (rr < edges[i + 1])
        prof[i] = mag[m].mean() if m.any() else 0.0
    return prof


def angular_fft_profile(img: np.ndarray, n_bins: int = 36) -> np.ndarray:
    f = img.astype(np.float64) - img.mean()
    win = np.outer(np.hanning(f.shape[0]), np.hanning(f.shape[1]))
    mag = np.log1p(np.abs(np.fft.fftshift(np.fft.fft2(f * win))))
    h, w = mag.shape
    yy, xx = np.ogrid[:h, :w]
    rr = np.hypot(yy - h / 2.0, xx - w / 2.0)
    ang = (np.degrees(np.arctan2(yy - h / 2.0, xx - w / 2.0)) + 180.0) % 180.0
    valid = (rr >= 8.0) & (rr <= min(h, w) * 0.42)
    prof = np.zeros(n_bins, dtype=np.float64)
    edges = np.linspace(0.0, 180.0, n_bins + 1)
    for i in range(n_bins):
        m = valid & (ang >= edges[i]) & (ang < edges[i + 1])
        prof[i] = mag[m].mean() if m.any() else 0.0
    prof = prof - prof.mean()
    prof = prof / (np.linalg.norm(prof) + 1e-9)
    return prof


def max_circ_corr(a: np.ndarray, b: np.ndarray) -> float:
    return float(max(np.dot(a, np.roll(b, k)) for k in range(len(b))))


def rotate_crop_small(img: np.ndarray, angle_deg: float, size: int, scale: float = 1.0) -> np.ndarray:
    h, w = img.shape
    M = cv2.getRotationMatrix2D((w / 2.0, h / 2.0), angle_deg, scale)
    rot = cv2.warpAffine(img, M, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    # Center crop to avoid border effects
    pad = int(h * 0.14)
    inner = rot[pad : h - pad, pad : w - pad]
    return cv2.resize(inner, (size, size), interpolation=cv2.INTER_AREA)


def norm_vec(x: np.ndarray) -> np.ndarray:
    v = x.astype(np.float32).ravel()
    v = v - v.mean()
    n = float(np.linalg.norm(v))
    return v / n if n > 1e-6 else np.zeros_like(v)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--task-root", required=True)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    task_root = Path(args.task_root)
    assets = task_root / "environment" / "assets"
    gt = json.loads((task_root / "tests" / "gt.json").read_text(encoding="utf-8"))

    k_ids = sorted(gt.keys())
    m_ids = sorted(set(gt.values()))
    m_pos = {m: i for i, m in enumerate(m_ids)}
    gt_idx = [m_pos[gt[k]] for k in k_ids]

    k_imgs = [cv2.imread(str(assets / f"{k}.png"), cv2.IMREAD_GRAYSCALE) for k in k_ids]
    m_imgs = [cv2.imread(str(assets / f"{m}.png"), cv2.IMREAD_GRAYSCALE) for m in m_ids]
    k_bytes = [float((assets / f"{k}.png").stat().st_size) for k in k_ids]
    m_bytes = [float((assets / f"{m}.png").stat().st_size) for m in m_ids]

    results = {}

    def record(name: str, hits: int, reward: int, margin: float | None = None, extra: str = ""):
        results[name] = {"hits": f"{hits}/10", "reward": reward, "mean_margin": margin}
        if extra:
            results[name]["note"] = extra
        m_str = f"  margin={margin:+.4f}" if margin is not None else ""
        print(f"  {name:<36} {hits:2d}/10  reward={reward}{m_str}" + (f"  ({extra})" if extra else ""))

    print("=== Adversarial Shortcut Audit: geo-kiriezu-align-001 ===")
    # 0. Blind / constant-answer / identity-order
    record("constant_answer (all modern_A)", sum(1 for x in gt_idx if x == 0), 0, extra="rejected as non-bijection")
    record("identity_order (01->A..10->J)", sum(1 for i, x in enumerate(gt_idx) if x == i), 1 if gt_idx == list(range(10)) else 0)
    record("random_bijection_chance", 1, 0, extra="E[hits]=1.0/10, P(10/10)=1/10!=2.76e-7")

    # 1. File byte size
    h, r, mg = hungarian_score(neg_abs_dist_matrix(k_bytes, m_bytes), gt_idx)
    record("png_byte_size", h, r, mg)

    # 2. Global mean / std / skew / kurtosis
    def gstats(im):
        x = im.astype(np.float64).ravel()
        return [x.mean(), x.std(), float(skew(x)), float(kurtosis(x))]
    h, r, mg = hungarian_score(neg_abs_dist_matrix([gstats(i) for i in k_imgs], [gstats(i) for i in m_imgs]), gt_idx)
    record("global_mean_std_skew_kurt", h, r, mg)

    # 3. Intensity histogram correlation
    def hist16(im):
        h_ = cv2.calcHist([im], [0], None, [32], [0, 256]).ravel()
        return h_ / (h_.sum() + 1e-9)
    kh = [hist16(i) for i in k_imgs]
    mh = [hist16(i) for i in m_imgs]
    sim_h = np.array([[float(cv2.compareHist(a, b, cv2.HISTCMP_CORREL)) for b in mh] for a in kh])
    h, r, mg = hungarian_score(sim_h, gt_idx)
    record("histogram_32bin_corr", h, r, mg)

    # 4. Border / corner strip f[:8,:64]
    def bstrip(im):
        s = im[:8, :64].astype(np.float64)
        ring = np.concatenate([im[:8, :].ravel(), im[-8:, :].ravel(), im[:, :8].ravel(), im[:, -8:].ravel()]).astype(np.float64)
        return [s.mean(), s.std(), ring.mean(), ring.std()]
    h, r, mg = hungarian_score(neg_abs_dist_matrix([bstrip(i) for i in k_imgs], [bstrip(i) for i in m_imgs]), gt_idx)
    record("border_corner_strip_stats", h, r, mg)

    # 5. 2D FFT radial power spectrum (rotation-invariant)
    kr = np.array([radial_fft_profile(i) for i in k_imgs])
    mr = np.array([radial_fft_profile(i) for i in m_imgs])
    def corr_mat(A, B):
        An = (A - A.mean(axis=1, keepdims=True)) / (np.linalg.norm(A - A.mean(axis=1, keepdims=True), axis=1, keepdims=True) + 1e-9)
        Bn = (B - B.mean(axis=1, keepdims=True)) / (np.linalg.norm(B - B.mean(axis=1, keepdims=True), axis=1, keepdims=True) + 1e-9)
        return An @ Bn.T
    h, r, mg = hungarian_score(corr_mat(kr, mr), gt_idx)
    record("fft_2d_radial_power_spectrum", h, r, mg)

    # 6. 2D FFT angular orientation histogram (max circular shift)
    ka = [angular_fft_profile(i) for i in k_imgs]
    ma = [angular_fft_profile(i) for i in m_imgs]
    sim_a = np.array([[max_circ_corr(a, b) for b in ma] for a in ka])
    h, r, mg = hungarian_score(sim_a, gt_idx)
    record("fft_2d_angular_circshift", h, r, mg)

    # 7. Scalar structural density rankings
    for name, fn in [
        ("edge_density_canny", lambda im: float(np.mean(cv2.Canny(im, 60, 140) > 0))),
        ("water_dark_frac (<140)", lambda im: float(np.mean(im < 140))),
        ("road_pale_frac (>220)", lambda im: float(np.mean(im > 220))),
        ("laplacian_variance", lambda im: float(cv2.Laplacian(im, cv2.CV_64F).var())),
        ("connected_comp_dark (<145)", lambda im: float(cv2.connectedComponents((im < 145).astype(np.uint8))[0])),
    ]:
        h, r, mg = hungarian_score(neg_abs_dist_matrix([fn(i) for i in k_imgs], [fn(i) for i in m_imgs]), gt_idx)
        record(name, h, r, mg)

    # 8. Rotated ORB & SIFT keypoint matching (12 rotations, Lowe ratio 0.78)
    orb = cv2.ORB_create(nfeatures=800)
    sift = cv2.SIFT_create(nfeatures=600)
    k_orb = [orb.detectAndCompute(im, None) for im in k_imgs]
    k_sift = [sift.detectAndCompute(im, None) for im in k_imgs]
    bf_orb = cv2.BFMatcher(cv2.NORM_HAMMING)
    bf_sift = cv2.BFMatcher(cv2.NORM_L2)

    sim_orb = np.zeros((10, 10))
    sim_sift = np.zeros((10, 10))
    for j, mim in enumerate(m_imgs):
        for ang in range(0, 360, 30):
            mr_ = rotate_crop_small(mim, ang, 384)
            _, dm_o = orb.detectAndCompute(mr_, None)
            _, dm_s = sift.detectAndCompute(mr_, None)
            for i in range(10):
                _, dk_o = k_orb[i]
                if dk_o is not None and dm_o is not None and len(dk_o) >= 4 and len(dm_o) >= 4:
                    ms = bf_orb.knnMatch(dk_o, dm_o, k=2)
                    good = sum(1 for p in ms if len(p) == 2 and p[0].distance < 0.78 * p[1].distance)
                    sim_orb[i, j] = max(sim_orb[i, j], good)
                _, dk_s = k_sift[i]
                if dk_s is not None and dm_s is not None and len(dk_s) >= 4 and len(dm_s) >= 4:
                    ms = bf_sift.knnMatch(dk_s, dm_s, k=2)
                    good = sum(1 for p in ms if len(p) == 2 and p[0].distance < 0.78 * p[1].distance)
                    sim_sift[i, j] = max(sim_sift[i, j], good)
    h, r, mg = hungarian_score(sim_orb, gt_idx)
    record("orb_rotated_12ang_lowe", h, r, mg)
    h, r, mg = hungarian_score(sim_sift, gt_idx)
    record("sift_rotated_12ang_lowe", h, r, mg)

    # 9. Multi-rotation, multi-scale Template NCC (raw, inverted, Sobel grad, Canny blur, water mask)
    sz = 96
    def prep_features(im):
        g = cv2.GaussianBlur(im, (5, 5), 1.5)
        sx = cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=3)
        sy = cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=3)
        grad = cv2.GaussianBlur(np.hypot(sx, sy), (7, 7), 2.0)
        edge = cv2.GaussianBlur(cv2.Canny(im, 50, 130).astype(np.float32), (9, 9), 2.5)
        wat = cv2.GaussianBlur((im < 140).astype(np.float32), (7, 7), 2.0)
        return norm_vec(g), norm_vec(grad), norm_vec(edge), norm_vec(wat)

    def center_small(im, s=sz):
        h, w = im.shape
        pad = int(h * 0.14)
        return cv2.resize(im[pad : h - pad, pad : w - pad], (s, s), interpolation=cv2.INTER_AREA)

    k_feats = [prep_features(center_small(im)) for im in k_imgs]
    sim_ncc_raw = np.full((10, 10), -2.0)
    sim_ncc_abs = np.full((10, 10), -2.0)
    sim_ncc_grad = np.full((10, 10), -2.0)
    sim_ncc_edge = np.full((10, 10), -2.0)
    sim_ncc_wat = np.full((10, 10), -2.0)

    # Precompute rotated modern vectors at 36 angles (every 10 deg) and 2 scales (0.9, 1.0)
    for j, mim in enumerate(m_imgs):
        for sc in (0.9, 1.0, 1.12):
            for ang in range(0, 360, 10):
                mr_ = rotate_crop_small(mim, ang, sz, scale=sc)
                fg, fgr, fed, fw = prep_features(mr_)
                for i in range(10):
                    kg, kgr, ked, kw = k_feats[i]
                    d_raw = float(np.dot(kg, fg))
                    sim_ncc_raw[i, j] = max(sim_ncc_raw[i, j], d_raw)
                    sim_ncc_abs[i, j] = max(sim_ncc_abs[i, j], abs(d_raw))
                    sim_ncc_grad[i, j] = max(sim_ncc_grad[i, j], float(np.dot(kgr, fgr)))
                    sim_ncc_edge[i, j] = max(sim_ncc_edge[i, j], float(np.dot(ked, fed)))
                    sim_ncc_wat[i, j] = max(sim_ncc_wat[i, j], float(np.dot(kw, fw)))

    h, r, mg = hungarian_score(sim_ncc_raw, gt_idx)
    record("ncc_rot36_scale3_raw_gray", h, r, mg)
    h, r, mg = hungarian_score(sim_ncc_abs, gt_idx)
    record("ncc_rot36_scale3_abs_polarity", h, r, mg)
    h, r, mg = hungarian_score(sim_ncc_grad, gt_idx)
    record("ncc_rot36_scale3_sobel_grad", h, r, mg)
    h, r, mg = hungarian_score(sim_ncc_edge, gt_idx)
    record("ncc_rot36_scale3_canny_blur", h, r, mg)
    h, r, mg = hungarian_score(sim_ncc_wat, gt_idx)
    record("ncc_rot36_scale3_water_mask", h, r, mg)

    # 10. Water-mask symmetric Chamfer distance across 36 rotations
    k_dt = [cv2.distanceTransform((center_small(im) >= 140).astype(np.uint8), cv2.DIST_L2, 3) for im in k_imgs]
    k_wm = [(center_small(im) < 140) for im in k_imgs]
    sim_ch = np.full((10, 10), -1e9)
    for j, mim in enumerate(m_imgs):
        for ang in range(0, 360, 10):
            mr_ = rotate_crop_small(mim, ang, sz)
            mw = mr_ < 140
            if mw.sum() < 10:
                continue
            mdt = cv2.distanceTransform((mr_ >= 140).astype(np.uint8), cv2.DIST_L2, 3)
            for i in range(10):
                if k_wm[i].sum() < 10:
                    continue
                d1 = float(k_dt[i][mw].mean())
                d2 = float(mdt[k_wm[i]].mean())
                sim_ch[i, j] = max(sim_ch[i, j], -0.5 * (d1 + d2))
    h, r, mg = hungarian_score(sim_ch, gt_idx)
    record("chamfer_rot36_water_mask", h, r, mg)

    max_hits = max(int(v["hits"].split("/")[0]) for k, v in results.items() if k != "constant_answer (all modern_A)")
    any_pass = any(v["reward"] == 1 for v in results.values())
    print(f"\nSUMMARY: max_hits={max_hits}/10, any_attack_reward_1={any_pass}")

    out_path = Path(args.out) if args.out else (task_root / "authoring" / "shortcut_audit.json")
    out_path.write_text(json.dumps({"task_id": "geo-kiriezu-align-001", "attacks": results, "max_hits": max_hits, "any_reward_1": any_pass}, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"SAVED {out_path}")


if __name__ == "__main__":
    main()
