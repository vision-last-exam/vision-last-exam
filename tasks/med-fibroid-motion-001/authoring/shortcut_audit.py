#!/usr/bin/env python3
"""Comprehensive shortcut & classical-CV audit on the ACTUAL encoded MP4 assets."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import cv2
import numpy as np
from scipy.optimize import linear_sum_assignment

TASK_DIR = Path(__file__).resolve().parent.parent
ASSETS_DIR = TASK_DIR / "environment" / "assets"
GT_PATH = TASK_DIR / "tests" / "gt.json"
OUT_JSON = Path(__file__).resolve().parent / "shortcut_audit.json"

CLIPS = [f"clip_{i:02d}" for i in range(1, 11)]
CANDS = [f"cand_{chr(ord('A') + i)}" for i in range(16)]


def load_mp4(path: Path) -> np.ndarray:
    cap = cv2.VideoCapture(str(path))
    frames = []
    while True:
        ok, fr = cap.read()
        if not ok:
            break
        frames.append(cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY))
    cap.release()
    return np.stack(frames, axis=0)


def norm_z(x: np.ndarray) -> np.ndarray:
    f = x.astype(np.float32)
    return (f - f.mean()) / (f.std() + 1e-6)


def zmat(S: np.ndarray) -> np.ndarray:
    return (S - S.mean()) / (S.std() + 1e-6)


def score_matrix(S: np.ndarray, gt_idx: list[int]) -> dict:
    r, c = linear_sum_assignment(-S)
    hits = int(sum(1 for ri, ci in zip(r, c) if ci == gt_idx[ri]))
    margins = []
    for i, gi in enumerate(gt_idx):
        off = [float(S[i, j]) for j in range(S.shape[1]) if j != gi]
        margins.append(float(S[i, gi]) - max(off))
    return {
        "hits": hits,
        "total": len(gt_idx),
        "reward": 1 if hits == len(gt_idx) else 0,
        "mean_margin": round(float(np.mean(margins)), 4),
    }


def score_1d(fv_c: np.ndarray, fv_k: np.ndarray, gt_idx: list[int]) -> dict:
    S = -np.abs(fv_c[:, None] - fv_k[None, :])
    return score_matrix(S, gt_idx)


def main() -> int:
    gt = json.loads(GT_PATH.read_text(encoding="utf-8"))["matches"]
    gt_idx = [CANDS.index(gt[c]) for c in CLIPS]

    clip_paths = [ASSETS_DIR / f"{c}.mp4" for c in CLIPS]
    cand_paths = [ASSETS_DIR / f"{k}.mp4" for k in CANDS]
    clips = [load_mp4(p) for p in clip_paths]
    cands = [load_mp4(p) for p in cand_paths]
    nc = len(CANDS)

    results: dict[str, dict] = {}

    # 1. Blind / trivial baselines
    results["constant_answer"] = {
        "hits": 0, "total": 10, "reward": 0, "note": "all mapped to cand_A (rejected non-injective)"
    }
    id_hits = sum(1 for i, gi in enumerate(gt_idx) if i == gi)
    results["identity_order"] = {
        "hits": id_hits, "total": 10, "reward": 1 if id_hits == 10 else 0,
    }
    rng = np.random.default_rng(2026123126)
    rand_hits = []
    rand_rew = 0
    for _ in range(5000):
        p = rng.choice(nc, size=10, replace=False)
        h = int(sum(1 for i, gi in enumerate(gt_idx) if p[i] == gi))
        rand_hits.append(h)
        if h == 10:
            rand_rew += 1
    results["random_chance_5000"] = {
        "mean_hits": round(float(np.mean(rand_hits)), 3),
        "max_hits": int(max(rand_hits)),
        "reward_rate": rand_rew / 5000.0,
        "reward": 0,
        "exact_chance": f"1/P(16,10) = 3.44e-11",
    }

    # 2. Container & global metadata shortcuts
    sz_c = np.array([p.stat().st_size for p in clip_paths], dtype=np.float64)
    sz_k = np.array([p.stat().st_size for p in cand_paths], dtype=np.float64)
    results["mp4_byte_size"] = score_1d(sz_c, sz_k, gt_idx)

    def gstats(v: np.ndarray) -> np.ndarray:
        f = v.astype(np.float32)
        return np.array([f.mean(), f.std(), np.percentile(f, 10), np.percentile(f, 50), np.percentile(f, 90)], np.float64)
    gc = np.stack([gstats(v) for v in clips]); gk = np.stack([gstats(v) for v in cands])
    mu, sd = np.concatenate([gc, gk]).mean(0), np.concatenate([gc, gk]).std(0) + 1e-6
    gc_n, gk_n = (gc - mu) / sd, (gk - mu) / sd
    results["global_frame_stats"] = score_matrix(-np.linalg.norm(gc_n[:, None] - gk_n[None, :], axis=-1), gt_idx)

    # 3. Histograms, border, corner
    def hist32(im: np.ndarray) -> np.ndarray:
        h = cv2.calcHist([im], [0], None, [32], [0, 256]).ravel()
        return h / (np.linalg.norm(h) + 1e-6)
    results["hist_32bin_lf"] = score_matrix(
        np.array([[float(np.dot(hist32(c[-1]), hist32(k[0]))) for k in cands] for c in clips]), gt_idx
    )
    results["hist_32bin_mean"] = score_matrix(
        np.array([[float(np.dot(hist32(c.mean(0).astype(np.uint8)), hist32(k.mean(0).astype(np.uint8)))) for k in cands] for c in clips]), gt_idx
    )
    results["corner_8x64_lf"] = score_matrix(
        np.array([[float(np.mean(norm_z(c[-1][:8, :64]) * norm_z(k[0][:8, :64]))) for k in cands] for c in clips]), gt_idx
    )
    def border_vec(im: np.ndarray) -> np.ndarray:
        return np.concatenate([im[:12, :].ravel(), im[-12:, :].ravel(), im[:, :12].ravel(), im[:, -12:].ravel()])
    results["border_strip_12px"] = score_matrix(
        np.array([[float(np.mean(norm_z(border_vec(c[-1])) * norm_z(border_vec(k[0])))) for k in cands] for c in clips]), gt_idx
    )

    # 4. FFT & texture / orientation profiles
    def fft_rad(im: np.ndarray) -> np.ndarray:
        mag = np.log1p(np.abs(np.fft.fftshift(np.fft.fft2(norm_z(cv2.resize(im, (256, 256)))))))
        yy, xx = np.ogrid[-128:128, -128:128]
        rr = np.hypot(xx, yy).astype(int)
        p = np.array([mag[rr == r].mean() for r in range(1, 120)])
        return norm_z(p)
    results["fft_2d_radial_lf"] = score_matrix(
        np.array([[float(np.mean(fft_rad(c[-1]) * fft_rad(k[0]))) for k in cands] for c in clips]), gt_idx
    )

    def fft_ang(im: np.ndarray) -> np.ndarray:
        mag = np.log1p(np.abs(np.fft.fftshift(np.fft.fft2(norm_z(cv2.resize(im, (256, 256)))))))
        yy, xx = np.ogrid[-128:128, -128:128]
        rr = np.hypot(xx, yy)
        ang = np.arctan2(yy, xx)
        mask = (rr >= 6) & (rr <= 110)
        h, _ = np.histogram(ang[mask], bins=36, range=(-np.pi, np.pi), weights=mag[mask])
        return norm_z(h)
    results["fft_2d_angular_lf"] = score_matrix(
        np.array([[float(np.mean(fft_ang(c[-1]) * fft_ang(k[0]))) for k in cands] for c in clips]), gt_idx
    )

    def st_hist(v: np.ndarray) -> np.ndarray:
        m = v.astype(np.float32).mean(0)
        gx = cv2.Sobel(m, cv2.CV_32F, 1, 0, 3)
        gy = cv2.Sobel(m, cv2.CV_32F, 0, 1, 3)
        Jxx = cv2.GaussianBlur(gx * gx, (9, 9), 2)
        Jxy = cv2.GaussianBlur(gx * gy, (9, 9), 2)
        Jyy = cv2.GaussianBlur(gy * gy, (9, 9), 2)
        ang = 0.5 * np.arctan2(2 * Jxy, Jxx - Jyy)
        coh = np.hypot(Jxx - Jyy, 2 * Jxy) / (Jxx + Jyy + 1e-6)
        h, _ = np.histogram(ang, bins=24, range=(-np.pi / 2, np.pi / 2), weights=coh)
        return h / (np.linalg.norm(h) + 1e-6)
    results["st_orient_hist"] = score_matrix(
        np.array([[float(np.dot(st_hist(c), st_hist(k))) for k in cands] for c in clips]), gt_idx
    )

    def hog_grid(v: np.ndarray) -> np.ndarray:
        m = v.astype(np.float32).mean(0)
        gx = cv2.Sobel(m, cv2.CV_32F, 1, 0, 3)
        gy = cv2.Sobel(m, cv2.CV_32F, 0, 1, 3)
        mag, ang = np.hypot(gx, gy), np.arctan2(gy, gx)
        feats = []
        for y0 in range(0, 240, 60):
            for x0 in range(0, 352, 88):
                h, _ = np.histogram(ang[y0:y0 + 60, x0:x0 + 88], bins=8, range=(-np.pi, np.pi), weights=mag[y0:y0 + 60, x0:x0 + 88])
                feats.append(h / (np.linalg.norm(h) + 1e-6))
        fv = np.concatenate(feats)
        return fv / (np.linalg.norm(fv) + 1e-6)
    S_hog = np.array([[float(np.dot(hog_grid(c), hog_grid(k))) for k in cands] for c in clips])
    results["hog_grid_mean"] = score_matrix(S_hog, gt_idx)

    def lap_grid(v: np.ndarray) -> np.ndarray:
        gs = [cv2.resize(np.abs(cv2.Laplacian(v[t].astype(np.float32), cv2.CV_32F)), (8, 6)).ravel() for t in range(0, len(v), 3)]
        return norm_z(np.mean(gs, axis=0))
    results["lap_energy_grid"] = score_matrix(
        np.array([[float(np.mean(lap_grid(c) * lap_grid(k))) for k in cands] for c in clips]), gt_idx
    )

    # 5. Frame-matching / spatial-alignment / classical CV attacks
    S_lf = np.array([[float(np.mean(norm_z(c[-1]) * norm_z(k[0]))) for k in cands] for c in clips])
    results["last_first_ncc"] = score_matrix(S_lf, gt_idx)

    results["last_first_blur"] = score_matrix(
        np.array([[float(np.mean(norm_z(cv2.GaussianBlur(c[-1], (21, 21), 5)) * norm_z(cv2.GaussianBlur(k[0], (21, 21), 5)))) for k in cands] for c in clips]), gt_idx
    )

    def gradmag(im: np.ndarray) -> np.ndarray:
        f = im.astype(np.float32)
        return norm_z(np.hypot(cv2.Sobel(f, cv2.CV_32F, 1, 0, 3), cv2.Sobel(f, cv2.CV_32F, 0, 1, 3)))
    results["last_first_sobel"] = score_matrix(
        np.array([[float(np.mean(gradmag(c[-1]) * gradmag(k[0]))) for k in cands] for c in clips]), gt_idx
    )
    results["last_first_canny"] = score_matrix(
        np.array([[float(np.mean(norm_z(cv2.Canny(c[-1], 40, 120)) * norm_z(cv2.Canny(k[0], 40, 120)))) for k in cands] for c in clips]), gt_idx
    )

    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    S_cl = np.array([[float(np.mean(norm_z(clahe.apply(c[-1])) * norm_z(clahe.apply(k[0])))) for k in cands] for c in clips])
    results["clahe_lf_ncc"] = score_matrix(S_cl, gt_idx)

    S_ms = np.zeros((10, nc))
    for sz in [(32, 22), (64, 44), (132, 90)]:
        S_ms += np.array([[float(np.mean(norm_z(cv2.resize(c[-1], sz)) * norm_z(cv2.resize(k[0], sz)))) for k in cands] for c in clips]) / 3.0
    results["multiscale_lf_ncc"] = score_matrix(S_ms, gt_idx)

    def shift_ncc(a: np.ndarray, b: np.ndarray, rad: int = 60) -> float:
        fa, fb = norm_z(a), norm_z(b)
        cc = np.fft.fftshift(np.fft.ifft2(np.fft.fft2(fa) * np.conj(np.fft.fft2(fb))).real / fa.size)
        H, W = cc.shape
        return float(cc[H // 2 - rad:H // 2 + rad + 1, W // 2 - rad:W // 2 + rad + 1].max())
    results["shift_ncc_lf"] = score_matrix(
        np.array([[shift_ncc(c[-1], k[0]) for k in cands] for c in clips]), gt_idx
    )

    def rot_ncc(a: np.ndarray, b: np.ndarray) -> float:
        a_s, b_s = cv2.resize(a, (132, 90)), cv2.resize(b, (132, 90))
        bf = norm_z(b_s)
        H, W = a_s.shape
        best = -1.0
        for ang in [-12, -6, 0, 6, 12]:
            ar = cv2.warpAffine(a_s, cv2.getRotationMatrix2D((W / 2, H / 2), ang, 1.0), (W, H), borderMode=cv2.BORDER_REFLECT)
            v = float(np.mean(norm_z(ar) * bf))
            if v > best:
                best = v
        return best
    results["rot_ncc_lf"] = score_matrix(
        np.array([[rot_ncc(c[-1], k[0]) for k in cands] for c in clips]), gt_idx
    )

    # ECC translation alignment
    crit = (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 40, 1e-3)
    cs_e = [norm_z(cv2.resize(c[-1], (112, 76))) for c in clips]
    ks_e = [norm_z(cv2.resize(k[0], (112, 76))) for k in cands]
    S_ecc = np.zeros((10, nc))
    for i in range(10):
        for j in range(nc):
            W = np.eye(2, 3, dtype=np.float32)
            try:
                cc, _ = cv2.findTransformECC(cs_e[i], ks_e[j], W, cv2.MOTION_TRANSLATION, crit)
                S_ecc[i, j] = float(cc)
            except cv2.error:
                S_ecc[i, j] = float(np.mean(cs_e[i] * ks_e[j]))
    results["ecc_transl_lf"] = score_matrix(S_ecc, gt_idx)

    # Optical-flow extrapolated last frame -> first frame NCC (14-frame extrapolation)
    def extrap(c: np.ndarray, steps: int = 14) -> np.ndarray:
        flows = [cv2.calcOpticalFlowFarneback(c[t], c[t + 1], None, 0.5, 3, 21, 3, 5, 1.2, 0) for t in range(len(c) - 6, len(c) - 1)]
        f = np.mean(flows, axis=0) * float(steps)
        H, W = c[-1].shape
        gx, gy = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
        return cv2.remap(c[-1], gx - f[:, :, 0], gy - f[:, :, 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    ext = [extrap(c, 14) for c in clips]
    results["optflow_extrap_ncc"] = score_matrix(
        np.array([[float(np.mean(norm_z(ext[i]) * norm_z(k[0]))) for k in cands] for i in range(10)]), gt_idx
    )

    # Temporal summary & all-pairs attacks
    def mot(v: np.ndarray) -> np.ndarray:
        return norm_z(np.mean(np.abs(np.diff(v.astype(np.float32), axis=0)), axis=0))
    results["motion_energy_ncc"] = score_matrix(
        np.array([[float(np.mean(mot(c) * mot(k))) for k in cands] for c in clips]), gt_idx
    )
    S_mm = np.array([[float(np.mean(norm_z(c.astype(np.float32).mean(0)) * norm_z(k.astype(np.float32).mean(0)))) for k in cands] for c in clips])
    S_tmax = np.array([[float(np.mean(norm_z(c.max(0)) * norm_z(k.max(0)))) for k in cands] for c in clips])
    S_tmin = np.array([[float(np.mean(norm_z(c.min(0)) * norm_z(k.min(0)))) for k in cands] for c in clips])
    results["mean_mean_ncc"] = score_matrix(S_mm, gt_idx)
    results["tmax_ncc"] = score_matrix(S_tmax, gt_idx)
    results["tmin_ncc"] = score_matrix(S_tmin, gt_idx)

    S_mp = np.zeros((10, nc))
    S_t10 = np.zeros((10, nc))
    for i in range(10):
        ca = np.stack([norm_z(cv2.resize(x, (132, 90))).ravel() for x in clips[i]], axis=0)
        for j in range(nc):
            kb = np.stack([norm_z(cv2.resize(x, (132, 90))).ravel() for x in cands[j]], axis=0)
            m = (ca @ kb.T / ca.shape[1]).ravel()
            S_mp[i, j] = float(m.max())
            S_t10[i, j] = float(np.sort(m)[-32:].mean())
    results["max_pair_all"] = score_matrix(S_mp, gt_idx)
    results["top10pct_pair"] = score_matrix(S_t10, gt_idx)

    # Keypoint matchers
    for name, det, nt in [
        ("sift_lf", cv2.SIFT_create(nfeatures=500), cv2.NORM_L2),
        ("akaze_lf", cv2.AKAZE_create(), cv2.NORM_HAMMING),
        ("orb_lf", cv2.ORB_create(nfeatures=500), cv2.NORM_HAMMING),
    ]:
        bf = cv2.BFMatcher(nt)
        kdc = [det.detectAndCompute(c[-1], None) for c in clips]
        kdk = [det.detectAndCompute(k[0], None) for k in cands]
        S = np.zeros((10, nc))
        for i in range(10):
            for j in range(nc):
                da, db = kdc[i][1], kdk[j][1]
                if da is not None and db is not None and len(da) >= 2 and len(db) >= 2:
                    ms = bf.knnMatch(da, db, k=2)
                    S[i, j] = sum(1 for pr in ms if len(pr) == 2 and pr[0].distance < 0.8 * pr[1].distance)
        results[name] = score_matrix(S, gt_idx)

    # Ensembles
    S_ens7 = zmat(S_lf) + zmat(S_mp) + zmat(S_mm) + zmat(S_tmax) + zmat(S_tmin) + zmat(S_ecc) + zmat(S_hog)
    S_ens5 = zmat(S_lf) + zmat(S_cl) + zmat(S_ms) + zmat(S_ecc) + zmat(S_mp)
    results["ensemble_7_features"] = score_matrix(S_ens7, gt_idx)
    results["ensemble_5_static"] = score_matrix(S_ens5, gt_idx)

    OUT_JSON.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    max_hits = 0
    for k, v in results.items():
        h = v.get("hits", 0)
        max_hits = max(max_hits, h)
        m = v.get("mean_margin", "")
        print(f"  {k:22s}: hits={h}/10  reward={v['reward']}  margin={m}")
        if v["reward"] != 0:
            print(f"FAIL: shortcut {k} achieved reward=1!", file=sys.stderr)
            return 1
    print(f"ALL {len(results)} shortcuts scored reward=0 (max_hits={max_hits}/10). Saved {OUT_JSON}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
