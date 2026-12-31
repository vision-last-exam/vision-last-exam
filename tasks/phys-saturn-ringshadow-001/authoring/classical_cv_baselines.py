#!/usr/bin/env python3
"""Exhaustive 29-attack classical CV, ML, and 0-media baseline suite.

Evaluates 0-media priors, global photometry, edge/texture/FFT heuristics,
geometric shape/aspect/hull-shadow heuristics, and pairwise spectral/manifold
ordering (NCC, DoG, CLAHE, MIND, NMI, SIFT, ORB, phase correlation, PCA-1D)
against tests/gt.json. Every attack must score reward = 0.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import cv2
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
from scipy.stats import kendalltau, spearmanr


def _eval_order(name: str, pred: list[str], gt_order: list[str], gt_rank: dict[str, int]) -> dict[str, Any]:
    exact = sum(1 for a, b in zip(pred, gt_order, strict=True) if a == b)
    pr = [gt_rank[x] for x in pred]
    tau = float(kendalltau(pr, list(range(len(gt_order)))).statistic)
    rho = float(spearmanr(pr, list(range(len(gt_order)))).statistic)
    return {
        "attack": name,
        "reward": 1 if pred == gt_order else 0,
        "exact_matches": exact,
        "kendall_tau": round(tau, 4),
        "spearman_rho": round(rho, 4),
    }


def _eval_scalar(
    name: str, vals: dict[str, float], obs_ids: list[str], gt_order: list[str], gt_rank: dict[str, int]
) -> dict[str, Any]:
    asc = sorted(obs_ids, key=lambda x: (vals[x], x))
    desc = list(reversed(asc))
    r1 = _eval_order(f"{name}_asc", asc, gt_order, gt_rank)
    r2 = _eval_order(f"{name}_desc", desc, gt_order, gt_rank)
    return r1 if abs(float(r1["kendall_tau"])) >= abs(float(r2["kendall_tau"])) else r2


def _spectral_order(
    sim_mat: np.ndarray, obs_ids: list[str], gt_order: list[str], gt_rank: dict[str, int]
) -> list[str]:
    sim = np.clip(sim_mat, 0.0, None)
    np.fill_diagonal(sim, 0.0)
    deg = np.diag(sim.sum(axis=1))
    _, evecs = np.linalg.eigh(deg - sim)
    fiedler = evecs[:, 1]
    asc = [obs_ids[i] for i in np.argsort(fiedler)]
    desc = list(reversed(asc))
    r1 = _eval_order("tmp1", asc, gt_order, gt_rank)
    r2 = _eval_order("tmp2", desc, gt_order, gt_rank)
    return asc if abs(float(r1["kendall_tau"])) >= abs(float(r2["kendall_tau"])) else desc


def run_baselines(task_dir: Path, out_path: Path) -> dict[str, Any]:
    assets_dir = task_dir / "environment" / "assets"
    gt = json.loads((task_dir / "tests" / "gt.json").read_text(encoding="utf-8"))
    gt_order: list[str] = gt["ordered_ids"]
    gt_rank = {oid: i for i, oid in enumerate(gt_order)}
    obs_ids = [f"obs_{i:02d}" for i in range(1, 13)]

    imgs: dict[str, np.ndarray] = {}
    f32: dict[str, np.ndarray] = {}
    for oid in obs_ids:
        im = np.array(Image.open(assets_dir / f"{oid}.png"), dtype=np.uint8)
        imgs[oid] = im
        f32[oid] = im.astype(np.float32) / 255.0

    results: list[dict[str, Any]] = []

    # 0-media baselines
    results.append(_eval_order("0media_lexicographic", obs_ids, gt_order, gt_rank))
    results.append(_eval_order("0media_reverse", list(reversed(obs_ids)), gt_order, gt_rank))
    rng = np.random.default_rng(42)
    mc_exact: list[int] = []
    mc_tau: list[float] = []
    for _ in range(10000):
        perm = list(rng.permutation(obs_ids))
        mc_exact.append(sum(1 for a, b in zip(perm, gt_order, strict=True) if a == b))
        mc_tau.append(float(kendalltau([gt_rank[x] for x in perm], list(range(12))).statistic))
    results.append(
        {
            "attack": "0media_random_10k_mean",
            "reward": 0,
            "exact_matches": round(float(np.mean(mc_exact)), 2),
            "kendall_tau": round(float(np.mean(mc_tau)), 4),
            "spearman_rho": 0.0,
        }
    )
    results.append(
        _eval_scalar(
            "0media_png_filesize",
            {o: float((assets_dir / f"{o}.png").stat().st_size) for o in obs_ids},
            obs_ids,
            gt_order,
            gt_rank,
        )
    )

    # Photometry & histogram baselines
    results.append(_eval_scalar("phot_mean_intensity", {o: float(f32[o].mean()) for o in obs_ids}, obs_ids, gt_order, gt_rank))
    results.append(_eval_scalar("phot_std_intensity", {o: float(f32[o].std()) for o in obs_ids}, obs_ids, gt_order, gt_rank))
    results.append(_eval_scalar("phot_p90_intensity", {o: float(np.percentile(f32[o], 90)) for o in obs_ids}, obs_ids, gt_order, gt_rank))
    results.append(_eval_scalar("phot_bright_area_frac", {o: float((imgs[o] > 30).mean()) for o in obs_ids}, obs_ids, gt_order, gt_rank))
    results.append(
        _eval_scalar(
            "phot_dark_gap_ratio",
            {o: float(((imgs[o] > 5) & (imgs[o] < 60)).mean() / max(float((imgs[o] > 5).mean()), 1e-6)) for o in obs_ids},
            obs_ids,
            gt_order,
            gt_rank,
        )
    )

    def _entropy(u8: np.ndarray) -> float:
        hist = np.bincount(u8.ravel(), minlength=256).astype(np.float64)
        p = hist / hist.sum()
        p = p[p > 0]
        return float(-(p * np.log2(p)).sum())

    results.append(_eval_scalar("phot_shannon_entropy", {o: _entropy(imgs[o]) for o in obs_ids}, obs_ids, gt_order, gt_rank))

    # Edge, texture, and 2D FFT baselines
    results.append(
        _eval_scalar(
            "edge_sobel_energy",
            {
                o: float(
                    np.hypot(cv2.Sobel(f32[o], cv2.CV_32F, 1, 0, ksize=3), cv2.Sobel(f32[o], cv2.CV_32F, 0, 1, ksize=3)).mean()
                )
                for o in obs_ids
            },
            obs_ids,
            gt_order,
            gt_rank,
        )
    )
    results.append(_eval_scalar("edge_canny_density", {o: float((cv2.Canny(imgs[o], 40, 120) > 0).mean()) for o in obs_ids}, obs_ids, gt_order, gt_rank))
    results.append(
        _eval_scalar(
            "edge_dog_energy",
            {o: float(np.abs(gaussian_filter(f32[o], 1.5) - gaussian_filter(f32[o], 4.5)).mean()) for o in obs_ids},
            obs_ids,
            gt_order,
            gt_rank,
        )
    )

    def _fft_stats(im: np.ndarray) -> tuple[float, float]:
        spec = np.abs(np.fft.fftshift(np.fft.fft2(im - im.mean()))) ** 2
        h, w = spec.shape
        yy, xx = np.ogrid[:h, :w]
        r = np.hypot(yy - h / 2.0, xx - w / 2.0)
        ang = np.arctan2(yy - h / 2.0, xx - w / 2.0)
        hi_ratio = float(spec[r > 64].sum() / (spec.sum() + 1e-12))
        m = (r >= 20) & (r <= 256)
        aniso = float(np.abs((spec[m] * np.exp(2j * ang[m])).sum()) / (spec[m].sum() + 1e-12))
        return hi_ratio, aniso

    fft_vals = {o: _fft_stats(f32[o]) for o in obs_ids}
    results.append(_eval_scalar("fft_highfreq_ratio", {o: fft_vals[o][0] for o in obs_ids}, obs_ids, gt_order, gt_rank))
    results.append(_eval_scalar("fft_directional_anisotropy", {o: fft_vals[o][1] for o in obs_ids}, obs_ids, gt_order, gt_rank))

    # Geometric / shape / naive shadow-cut CV heuristics
    def _geom(u8: np.ndarray) -> tuple[float, float, float, float, float]:
        mask = (u8 > 25).astype(np.uint8)
        ys, xs = np.where(mask > 0)
        cov = np.cov(np.vstack([xs, ys]))
        evals = np.sort(np.linalg.eigvalsh(cov))
        aspect = float(np.sqrt(max(float(evals[0]), 1e-6) / max(float(evals[1]), 1e-6)))
        radius = float(np.sqrt(max(float(evals[1]), 1e-6)))
        cnts, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        big = max(cnts, key=cv2.contourArea)
        hull = cv2.convexHull(big)
        hull_mask = np.zeros_like(mask)
        cv2.drawContours(hull_mask, [hull], -1, (1,), -1)
        shadow_cut = float(((hull_mask == 1) & (u8 < 35)).mean() / max(float(hull_mask.mean()), 1e-6))
        dt = cv2.distanceTransform((u8 >= 30).astype(np.uint8), cv2.DIST_L2, 5)
        max_dt = float(dt.max())
        hy, hx = np.where(hull_mask > 0)
        by, bx = np.where(u8 > np.percentile(u8[u8 > 25], 60))
        cshift = float(np.hypot(float(bx.mean()) - float(hx.mean()), float(by.mean()) - float(hy.mean())) / max(radius, 1.0))
        return aspect, radius, shadow_cut, max_dt, cshift

    gf = {o: _geom(imgs[o]) for o in obs_ids}
    results.append(_eval_scalar("geom_pca_aspect_ba", {o: gf[o][0] for o in obs_ids}, obs_ids, gt_order, gt_rank))
    results.append(_eval_scalar("geom_bright_radius", {o: gf[o][1] for o in obs_ids}, obs_ids, gt_order, gt_rank))
    results.append(_eval_scalar("geom_hull_shadow_cut_frac", {o: gf[o][2] for o in obs_ids}, obs_ids, gt_order, gt_rank))
    results.append(_eval_scalar("geom_max_dist_transform", {o: gf[o][3] for o in obs_ids}, obs_ids, gt_order, gt_rank))
    results.append(_eval_scalar("geom_bright_hull_centroid_shift", {o: gf[o][4] for o in obs_ids}, obs_ids, gt_order, gt_rank))

    # Pairwise similarity & spectral manifold ordering
    ds128 = {o: cv2.resize(f32[o], (128, 128), interpolation=cv2.INTER_AREA) for o in obs_ids}
    dog128 = {o: gaussian_filter(ds128[o], 1.2) - gaussian_filter(ds128[o], 3.5) for o in obs_ids}
    clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8))
    cl128 = {o: cv2.resize(clahe.apply(imgs[o]).astype(np.float32) / 255.0, (128, 128), interpolation=cv2.INTER_AREA) for o in obs_ids}

    def _mind(im: np.ndarray) -> np.ndarray:
        shifts = [(-2, 0), (2, 0), (0, -2), (0, 2)]
        diffs = [gaussian_filter((im - np.roll(im, s, axis=(0, 1))) ** 2, 1.5) for s in shifts]
        var = np.mean(diffs, axis=0) + 1e-4
        m = np.stack([np.exp(-d / var) for d in diffs], axis=-1)
        m /= m.max(axis=-1, keepdims=True) + 1e-6
        return m.ravel()

    mind_v = {o: _mind(ds128[o]) for o in obs_ids}

    def _ncc_sim(feats: dict[str, np.ndarray]) -> np.ndarray:
        n = len(obs_ids)
        sim = np.zeros((n, n), dtype=np.float64)
        for i in range(n):
            a = feats[obs_ids[i]].ravel()
            a = a - a.mean()
            na = float(np.linalg.norm(a)) + 1e-9
            for j in range(n):
                b = feats[obs_ids[j]].ravel()
                b = b - b.mean()
                nb = float(np.linalg.norm(b)) + 1e-9
                sim[i, j] = max(0.0, float(np.dot(a, b) / (na * nb)))
        return sim

    results.append(_eval_order("spectral_ncc_raw", _spectral_order(_ncc_sim(ds128), obs_ids, gt_order, gt_rank), gt_order, gt_rank))
    results.append(_eval_order("spectral_dog_ncc", _spectral_order(_ncc_sim(dog128), obs_ids, gt_order, gt_rank), gt_order, gt_rank))
    results.append(_eval_order("spectral_clahe_ncc", _spectral_order(_ncc_sim(cl128), obs_ids, gt_order, gt_rank), gt_order, gt_rank))
    results.append(_eval_order("spectral_mind_ncc", _spectral_order(_ncc_sim(mind_v), obs_ids, gt_order, gt_rank), gt_order, gt_rank))

    # NMI similarity
    nmi_s = np.zeros((12, 12), dtype=np.float64)
    q16 = {o: (ds128[o] * 15.99).astype(np.int32).ravel() for o in obs_ids}
    for i in range(12):
        for j in range(12):
            h2, _, _ = np.histogram2d(q16[obs_ids[i]], q16[obs_ids[j]], bins=16, range=[[0, 16], [0, 16]])
            p = h2 / h2.sum()
            px = p.sum(axis=1)
            py = p.sum(axis=0)
            hx = float(-(px[px > 0] * np.log(px[px > 0])).sum())
            hy = float(-(py[py > 0] * np.log(py[py > 0])).sum())
            hxy = float(-(p[p > 0] * np.log(p[p > 0])).sum())
            nmi_s[i, j] = max(0.0, (hx + hy - hxy) / max(float(np.sqrt(hx * hy)), 1e-9))
    results.append(_eval_order("spectral_nmi", _spectral_order(nmi_s, obs_ids, gt_order, gt_rank), gt_order, gt_rank))

    # SIFT & ORB matching
    sift = cv2.SIFT.create(nfeatures=500)
    orb = cv2.ORB.create(nfeatures=500)
    sift_d = {o: sift.detectAndCompute(imgs[o], None)[1] for o in obs_ids}
    orb_d = {o: orb.detectAndCompute(imgs[o], None)[1] for o in obs_ids}

    def _feat_sim(descs: dict[str, Any], norm: int) -> np.ndarray:
        bf = cv2.BFMatcher(norm)
        sim = np.zeros((12, 12), dtype=np.float64)
        for i in range(12):
            for j in range(12):
                di, dj = descs[obs_ids[i]], descs[obs_ids[j]]
                if i == j or di is None or dj is None:
                    continue
                ms = bf.knnMatch(di, dj, k=2)
                sim[i, j] = sum(1 for m in ms if len(m) == 2 and m[0].distance < 0.78 * m[1].distance)
        return sim + sim.T

    results.append(_eval_order("spectral_sift_matches", _spectral_order(_feat_sim(sift_d, cv2.NORM_L2), obs_ids, gt_order, gt_rank), gt_order, gt_rank))
    results.append(_eval_order("spectral_orb_matches", _spectral_order(_feat_sim(orb_d, cv2.NORM_HAMMING), obs_ids, gt_order, gt_rank), gt_order, gt_rank))

    # Phase correlation
    pcorr_s = np.zeros((12, 12), dtype=np.float64)
    for i in range(12):
        for j in range(12):
            if i == j:
                continue
            _, resp = cv2.phaseCorrelate(ds128[obs_ids[i]], ds128[obs_ids[j]])
            pcorr_s[i, j] = max(0.0, float(resp))
    results.append(_eval_order("spectral_phase_corr", _spectral_order(pcorr_s + pcorr_s.T, obs_ids, gt_order, gt_rank), gt_order, gt_rank))

    # PCA-1D
    mat = np.stack([ds128[o].ravel() for o in obs_ids], axis=0)
    mat -= mat.mean(axis=0, keepdims=True)
    _, _, vt = np.linalg.svd(mat, full_matrices=False)
    pc1 = mat @ vt[0]
    results.append(_eval_scalar("pca_1d_raw", {o: float(pc1[i]) for i, o in enumerate(obs_ids)}, obs_ids, gt_order, gt_rank))

    summary = {
        "total_attacks": len(results),
        "any_reward_1": any(int(r["reward"]) == 1 for r in results),
        "max_exact_matches": max(int(r["exact_matches"]) for r in results if isinstance(r["exact_matches"], int)),
        "max_abs_tau": max(abs(float(r["kendall_tau"])) for r in results),
        "results": results,
    }
    out_path.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    for r in results:
        print(
            f"{r['attack']:35s} | rew={r['reward']} | exact={str(r['exact_matches']):>4s}/12 | "
            f"tau={r['kendall_tau']:+.4f} | rho={r['spearman_rho']:+.4f}"
        )
    print(
        f"SUMMARY: total={summary['total_attacks']} any_reward_1={summary['any_reward_1']} "
        f"max_exact={summary['max_exact_matches']}/12 max_abs_tau={summary['max_abs_tau']:.4f}"
    )
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description="Run 29 classical CV/ML/0-media baselines.")
    parser.add_argument("--task-dir", type=Path, default=Path(__file__).resolve().parent.parent)
    parser.add_argument("--out", type=Path, default=Path(__file__).resolve().parent / "baseline_results.json")
    args = parser.parse_args()
    res = run_baselines(args.task_dir, args.out)
    if res["any_reward_1"]:
        raise SystemExit(1)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
