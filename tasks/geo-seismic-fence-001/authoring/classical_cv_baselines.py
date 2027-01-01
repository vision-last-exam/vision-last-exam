#!/usr/bin/env python3
"""Comprehensive classical CV (>=28 baselines), RK2 diagnostics, and 100% walls-only 3D RGT solvability audit.

Evaluates:
1. 29 non-RGT baselines (classical 2D CV, boundary, linear-dip, spectral, texture, keypoint,
   azimuth, and 0-media/metadata baselines) — verifying all score reward = 0 on B2_L96_G20_dt28.
2. Blind bespoke 3D dip-field RK2 midpoint diagnostics (8 configs).
3. 100% Walls-Only Blind 3D Periodic-RGT + Coons solver (`solution/solve.py`) across 7 distinct
   parameter perturbations (ZERO access to hidden Parihaka interior cube or gt.json inside solver),
   plus exact per-block true vs decoy vs best-other correlation and 2x2 joint margin breakdown.
4. Optional secondary check against raw Parihaka cube for per-block vertical autocorrelation at dt=28.
"""

from __future__ import annotations

import json
import math
import os
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image
from scipy import ndimage, optimize
from skimage.feature import graycomatrix, graycoprops, hog
from skimage.metrics import structural_similarity as ssim

TASK_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(TASK_DIR / "solution"))
import solve as walls_only_solver  # noqa: E402

ASSETS_DIR = TASK_DIR / "environment" / "assets"
GT_PATH = TASK_DIR / "tests" / "gt.json"
PROV_PATH = TASK_DIR / "authoring" / "provenance.json"
DEFAULT_SRC_NPY = Path(os.environ.get("PARIHAKA_NPY", "/Volumes/SSD/tmp/vle_task11/seismic/parihaka_seismic.npy"))

B_XY = 96
B_T = 128
TM = 64
G = 20
SL = B_XY - 2 * G  # 56
PANEL_BOXES = {
    "N": (24, 52),
    "S": (168, 52),
    "W": (24, 248),
    "E": (168, 248),
}


def znorm(a: np.ndarray) -> np.ndarray:
    x = a.astype(np.float64)
    return (x - x.mean()) / (x.std() + 1e-8)


def pcorr(a: np.ndarray, b: np.ndarray) -> float:
    x = a.ravel().astype(np.float64) - float(a.mean())
    y = b.ravel().astype(np.float64) - float(b.mean())
    den = float(np.linalg.norm(x) * np.linalg.norm(y))
    return float(np.dot(x, y) / den) if den > 1e-12 else 0.0


def cos_sim(a: np.ndarray, b: np.ndarray) -> float:
    x = a.ravel().astype(np.float64)
    y = b.ravel().astype(np.float64)
    den = float(np.linalg.norm(x) * np.linalg.norm(y))
    return float(np.dot(x, y) / den) if den > 1e-12 else 0.0


def load_walls(fid: str) -> dict[str, np.ndarray]:
    im = np.array(Image.open(ASSETS_DIR / f"{fid}.png"), dtype=np.uint8)
    return {k: im[py : py + B_T, px : px + B_XY].T.astype(np.float64) for k, (px, py) in PANEL_BOXES.items()}


def load_slice(sid: str) -> np.ndarray:
    return np.array(Image.open(ASSETS_DIR / f"{sid}.png"), dtype=np.uint8).T.astype(np.float64)


def mind_descriptor(img: np.ndarray, r: int = 1, patch: int = 1) -> np.ndarray:
    arr = znorm(img)
    h, w = arr.shape
    shifts = [(-r, 0), (r, 0), (0, -r), (0, r)]
    ssd_list = []
    for dy, dx in shifts:
        sh = np.roll(np.roll(arr, dy, axis=0), dx, axis=1)
        ssd_list.append(ndimage.uniform_filter((arr - sh) ** 2, size=2 * patch + 1))
    stack = np.stack(ssd_list, axis=-1)
    v = np.mean(stack, axis=-1, keepdims=True) + 1e-6
    return np.exp(-stack / v).reshape(h, w, -1)


def dog_image(img: np.ndarray) -> np.ndarray:
    x = znorm(img)
    return ndimage.gaussian_filter(x, 1.0) - ndimage.gaussian_filter(x, 2.5)


def clahe_u8(img: np.ndarray) -> np.ndarray:
    u = np.clip(img, 0, 255).astype(np.uint8)
    return cv2.createCLAHE(clipLimit=2.0, tileGridSize=(4, 4)).apply(u).astype(np.float64)


def gabor_vec(img: np.ndarray) -> np.ndarray:
    x = znorm(img).astype(np.float32)
    feats = []
    for theta in (0, math.pi / 4, math.pi / 2, 3 * math.pi / 4):
        for lambd in (6.0, 12.0):
            kern = cv2.getGaborKernel((11, 11), 3.0, theta, lambd, 0.5, 0, ktype=cv2.CV_32F)
            resp = cv2.filter2D(x, cv2.CV_32F, kern)
            feats.extend([float(resp.mean()), float(resp.std()), float(np.mean(np.abs(resp)))])
    return np.array(feats, dtype=np.float64)


def glcm_vec(img: np.ndarray) -> np.ndarray:
    q = np.clip((img / 16.0).astype(np.uint8), 0, 15)
    g = graycomatrix(q, distances=[1, 3], angles=[0, math.pi / 2], levels=16, symmetric=True, normed=True)
    out = []
    for prop in ("contrast", "dissimilarity", "homogeneity", "energy", "correlation"):
        out.extend(graycoprops(g, prop).ravel().tolist())
    return np.array(out, dtype=np.float64)


def hist_quantiles(img: np.ndarray) -> np.ndarray:
    u = np.clip(img, 0, 255).astype(np.float64)
    qs = np.percentile(u, [5, 10, 25, 50, 75, 90, 95])
    h, _ = np.histogram(u, bins=16, range=(0, 256), density=True)
    return np.concatenate([qs / 255.0, h * 16.0])


def fft_radial_mag(img: np.ndarray) -> np.ndarray:
    x = znorm(img)
    s = np.abs(np.fft.fftshift(np.fft.fft2(x)))
    return cv2.resize(np.log1p(s).astype(np.float32), (28, 28), interpolation=cv2.INTER_AREA).ravel()


def mutual_info(a: np.ndarray, b: np.ndarray, bins: int = 16) -> float:
    h, _, _ = np.histogram2d(a.ravel(), b.ravel(), bins=bins)
    pxy = h / (h.sum() + 1e-12)
    px = pxy.sum(axis=1, keepdims=True)
    py = pxy.sum(axis=0, keepdims=True)
    nz = pxy > 0
    return float(np.sum(pxy[nz] * np.log(pxy[nz] / ((px @ py)[nz] + 1e-12))))


def shannon_entropy(img: np.ndarray) -> float:
    h, _ = np.histogram(np.clip(img, 0, 255), bins=32, range=(0, 256), density=True)
    nz = h > 0
    return float(-np.sum(h[nz] * np.log2(h[nz] + 1e-12)))


def coons_flat(walls: dict[str, np.ndarray]) -> np.ndarray:
    xs = np.arange(G, B_XY - G, dtype=np.float64)
    ys = np.arange(G, B_XY - G, dtype=np.float64)
    X, Y = np.meshgrid(xs, ys, indexing="ij")
    wx = X / (B_XY - 1.0)
    wy = Y / (B_XY - 1.0)
    N, S, W, E = walls["N"], walls["S"], walls["W"], walls["E"]
    cN = N[G : B_XY - G, TM][:, None]
    cS = S[G : B_XY - G, TM][:, None]
    cW = W[G : B_XY - G, TM][None, :]
    cE = E[G : B_XY - G, TM][None, :]
    return (
        (1.0 - wy) * cN
        + wy * cS
        + (1.0 - wx) * cW
        + wx * cE
        - (
            (1.0 - wx) * (1.0 - wy) * N[0, TM]
            + wx * (1.0 - wy) * N[-1, TM]
            + (1.0 - wx) * wy * S[0, TM]
            + wx * wy * S[-1, TM]
        )
    )


def laplace_inpaint(walls: dict[str, np.ndarray]) -> np.ndarray:
    N, S, W, E = walls["N"], walls["S"], walls["W"], walls["E"]
    grid = np.zeros((B_XY, B_XY), dtype=np.float64)
    grid[:, 0] = N[:, TM]
    grid[:, -1] = S[:, TM]
    grid[0, :] = W[:, TM]
    grid[-1, :] = E[:, TM]
    for _ in range(400):
        grid[1:-1, 1:-1] = 0.25 * (grid[:-2, 1:-1] + grid[2:, 1:-1] + grid[1:-1, :-2] + grid[1:-1, 2:])
    return grid[G : B_XY - G, G : B_XY - G]


def dip_eig_2d(wall: np.ndarray, sg: float = 1.5, st: float | tuple[float, float] = 5.0) -> np.ndarray:
    w = ndimage.gaussian_filter(wall, sg)
    gx = np.gradient(w, axis=0)
    gt = np.gradient(w, axis=1)
    Jxx = ndimage.gaussian_filter(gx * gx, st)
    Jxt = ndimage.gaussian_filter(gx * gt, st)
    Jtt = ndimage.gaussian_filter(gt * gt, st)
    tr = Jxx + Jtt
    det = np.maximum(Jxx * Jtt - Jxt * Jxt, 0.0)
    disc = np.sqrt(np.maximum(0.25 * tr * tr - det, 0.0))
    lam_min = 0.5 * tr - disc
    vx = Jtt - lam_min
    vt = -Jxt
    return np.clip(np.where(np.abs(vx) > 1e-8, vt / np.where(np.abs(vx) > 1e-8, vx, 1.0), 0.0), -2.5, 2.5)


def coons_planar_dip(walls: dict[str, np.ndarray], dips: tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]) -> np.ndarray:
    """Simple planar-dip-shifted Coons/IDW (constant median p, q; no curved 3D RGT)."""
    dN, dS, dW, dE = dips
    p = 0.5 * (float(np.median(dN[:, TM - 5 : TM + 6])) + float(np.median(dS[:, TM - 5 : TM + 6])))
    q = 0.5 * (float(np.median(dW[:, TM - 5 : TM + 6])) + float(np.median(dE[:, TM - 5 : TM + 6])))
    xs = np.arange(G, B_XY - G, dtype=np.float64)
    ys = np.arange(G, B_XY - G, dtype=np.float64)
    X, Y = np.meshgrid(xs, ys, indexing="ij")
    tN = np.clip(TM - q * Y, 0.0, B_T - 1.0)
    tS = np.clip(TM + q * (B_XY - 1.0 - Y), 0.0, B_T - 1.0)
    tW = np.clip(TM - p * X, 0.0, B_T - 1.0)
    tE = np.clip(TM + p * (B_XY - 1.0 - X), 0.0, B_T - 1.0)
    pN = ndimage.map_coordinates(walls["N"], [X, tN], order=1, mode="nearest")
    pS = ndimage.map_coordinates(walls["S"], [X, tS], order=1, mode="nearest")
    pW = ndimage.map_coordinates(walls["W"], [Y, tW], order=1, mode="nearest")
    pE = ndimage.map_coordinates(walls["E"], [Y, tE], order=1, mode="nearest")
    wN = 1.0 / (Y + 1.0) ** 2
    wS = 1.0 / (B_XY - Y) ** 2
    wW = 1.0 / (X + 1.0) ** 2
    wE = 1.0 / (B_XY - X) ** 2
    return (wN * pN + wS * pS + wW * pW + wE * pE) / (wN + wS + wW + wE)


def strike_pred_angle(walls: dict[str, np.ndarray]) -> float:
    p = 0.5 * (float(np.median(dip_eig_2d(walls["N"])[:, TM - 6 : TM + 7])) + float(np.median(dip_eig_2d(walls["S"])[:, TM - 6 : TM + 7])))
    q = 0.5 * (float(np.median(dip_eig_2d(walls["W"])[:, TM - 6 : TM + 7])) + float(np.median(dip_eig_2d(walls["E"])[:, TM - 6 : TM + 7])))
    return float(math.atan2(-p, q) % math.pi)


def slice_strike_angle(sl: np.ndarray) -> float:
    w = ndimage.gaussian_filter(sl, 1.2)
    gx = np.gradient(w, axis=0)
    gy = np.gradient(w, axis=1)
    Jxx = float(np.mean(gx * gx))
    Jxy = float(np.mean(gx * gy))
    Jyy = float(np.mean(gy * gy))
    theta = 0.5 * math.atan2(2.0 * Jxy, Jxx - Jyy)
    return float((theta + math.pi / 2.0) % math.pi)


def keypoint_matches(img_a: np.ndarray, img_b: np.ndarray, detector_name: str) -> float:
    a = np.clip(img_a, 0, 255).astype(np.uint8)
    b = np.clip(img_b, 0, 255).astype(np.uint8)
    if detector_name == "SIFT":
        det = cv2.SIFT_create()
        norm = cv2.NORM_L2
    elif detector_name == "ORB":
        det = cv2.ORB_create(nfeatures=500)
        norm = cv2.NORM_HAMMING
    else:
        raise ValueError(f"Unsupported detector: {detector_name}")
    _, da = det.detectAndCompute(a, None)
    _, db = det.detectAndCompute(b, None)
    if da is None or db is None or len(da) < 2 or len(db) < 2:
        return 0.0
    matches = cv2.BFMatcher(norm).knnMatch(da, db, k=2)
    return float(sum(1 for pair in matches if len(pair) == 2 and pair[0].distance < 0.8 * pair[1].distance))


def rk2_midpoint_predict(
    walls: dict[str, np.ndarray],
    t_eval: float,
    sg: float = 1.5,
    st: float | tuple[float, float] = 5.0,
    pow_w: float = 2.0,
) -> np.ndarray:
    """2nd-order midpoint (RK2) open-loop ray integration using linearly interpolated wall dips."""
    dN = dip_eig_2d(walls["N"], sg, st)
    dS = dip_eig_2d(walls["S"], sg, st)
    dW = dip_eig_2d(walls["W"], sg, st)
    dE = dip_eig_2d(walls["E"], sg, st)
    xs = np.arange(G, B_XY - G, dtype=np.float64)
    ys = np.arange(G, B_XY - G, dtype=np.float64)
    X, Y = np.meshgrid(xs, ys, indexing="ij")

    def tr(dA: np.ndarray, dB: np.ndarray, s_start: np.ndarray, s_end_val: float, w_arr: np.ndarray) -> np.ndarray:
        t = np.full_like(s_start, float(t_eval))
        ds = 1.0 if s_end_val > float(s_start.min()) else -1.0
        s = s_start.copy()
        for _ in range(int(np.max(np.abs(s_end_val - s_start)))):
            act = (ds * (s_end_val - s)) > 0
            if not np.any(act):
                break
            sa = s[act]
            ta = np.clip(t[act], 0, B_T - 1)
            wa = w_arr[act]
            k1 = (1 - wa) * ndimage.map_coordinates(dA, [sa, ta], order=1, mode="nearest") + wa * ndimage.map_coordinates(dB, [sa, ta], order=1, mode="nearest")
            s_mid = np.clip(sa + 0.5 * ds, 0, B_XY - 1)
            t_mid = np.clip(ta + 0.5 * ds * k1, 0, B_T - 1)
            k2 = (1 - wa) * ndimage.map_coordinates(dA, [s_mid, t_mid], order=1, mode="nearest") + wa * ndimage.map_coordinates(dB, [s_mid, t_mid], order=1, mode="nearest")
            t[act] = np.clip(ta + ds * k2, 0, B_T - 1)
            s[act] = sa + ds
        return t

    wx = X / (B_XY - 1.0)
    wy = Y / (B_XY - 1.0)
    tN = tr(dW, dE, Y, 0.0, wx)
    tS = tr(dW, dE, Y, float(B_XY - 1), wx)
    tW = tr(dN, dS, X, 0.0, wy)
    tE = tr(dN, dS, X, float(B_XY - 1), wy)
    pN = ndimage.map_coordinates(walls["N"], [X, tN], order=1, mode="nearest")
    pS = ndimage.map_coordinates(walls["S"], [X, tS], order=1, mode="nearest")
    pW = ndimage.map_coordinates(walls["W"], [Y, tW], order=1, mode="nearest")
    pE = ndimage.map_coordinates(walls["E"], [Y, tE], order=1, mode="nearest")
    wN = 1.0 / (Y + 1.0) ** pow_w
    wS = 1.0 / (B_XY - 1.0 - Y + 1.0) ** pow_w
    wW = 1.0 / (X + 1.0) ** pow_w
    wE = 1.0 / (B_XY - 1.0 - X + 1.0) ** pow_w
    return (wN * pN + wS * pS + wW * pW + wE * pE) / (wN + wS + wW + wE)


def ds_norm(s: np.ndarray) -> np.ndarray:
    return (s - s.mean(axis=1, keepdims=True)) / (s.std(axis=1, keepdims=True) + 1e-8) + (s - s.mean(axis=0, keepdims=True)) / (s.std(axis=0, keepdims=True) + 1e-8)


def eval_matrix(sim: np.ndarray, gt_indices: list[int], decoy_indices: list[int], seed: int = 7) -> dict[str, object]:
    rng = np.random.default_rng(seed)
    n, m = sim.shape
    perm = rng.permutation(m)
    sp = sim[:, perm]
    r_idx, c_idx = optimize.linear_sum_assignment(-sp)
    assigned = np.full(n, -1, dtype=int)
    for ri, cj in zip(r_idx, c_idx, strict=True):
        assigned[ri] = int(perm[cj])
    hits = int(np.sum(assigned == np.array(gt_indices)))
    top1 = int(np.sum(np.argmax(sim, axis=1) == np.array(gt_indices)))
    diag = float(np.mean([sim[i, gt_indices[i]] for i in range(n)]))
    dec = float(np.mean([sim[i, decoy_indices[i]] for i in range(n)]))
    pw = int(np.sum([sim[i, gt_indices[i]] > sim[i, decoy_indices[i]] for i in range(n)]))
    return {
        "hungarian_hits": f"{hits}/{n}",
        "hits": hits,
        "acc": round(hits / n, 4),
        "reward": 1 if hits == n else 0,
        "top1": f"{top1}/{n}",
        "pairwise_true_gt_decoy": f"{pw}/{n}",
        "mean_true": round(diag, 4),
        "mean_decoy": round(dec, 4),
    }


def main() -> None:
    gt = json.loads(GT_PATH.read_text(encoding="utf-8"))
    prov = json.loads(PROV_PATH.read_text(encoding="utf-8"))
    fences = gt["fences"]
    cands = gt["candidates"]
    cand_pos = {c: i for i, c in enumerate(cands)}
    decoy_by_owner = {r["owner_fence"]: r["slice_id"] for r in prov["candidates"] if r["kind"] == "off_depth_decoy"}
    gt_idx = [cand_pos[gt["mapping"][f]] for f in fences]
    dec_idx = [cand_pos[decoy_by_owner[f]] for f in fences]
    dt_decoy = int(prov["parameters"]["decoy_depth_shift_dt"])

    walls_all = [load_walls(f) for f in fences]
    slices_all = [load_slice(c) for c in cands]
    n, m = len(fences), len(cands)

    coons_preds = [coons_flat(w) for w in walls_all]
    lap_preds = [laplace_inpaint(w) for w in walls_all]
    fence_summary = [
        cv2.resize(
            np.block([[w["N"].T, w["S"].T], [w["W"].T, w["E"].T]]).astype(np.float32),
            (SL, SL),
            interpolation=cv2.INTER_AREA,
        ).astype(np.float64)
        for w in walls_all
    ]

    results: dict[str, dict[str, object]] = {}

    def run_sim(name: str, fn) -> None:
        sim = np.zeros((n, m), dtype=np.float64)
        for i in range(n):
            for j in range(m):
                sim[i, j] = float(fn(i, j))
        results[name] = eval_matrix(sim, gt_idx, dec_idx)

    coons_minds = [mind_descriptor(p) for p in coons_preds]
    slice_minds = [mind_descriptor(s) for s in slices_all]
    coons_cl_minds = [mind_descriptor(clahe_u8(p)) for p in coons_preds]
    slice_cl_minds = [mind_descriptor(clahe_u8(s)) for s in slices_all]
    coons_dogs = [dog_image(clahe_u8(p)) for p in coons_preds]
    slice_dogs = [dog_image(clahe_u8(s)) for s in slices_all]
    coons_sobel = [np.hypot(cv2.Sobel(p.astype(np.float32), cv2.CV_32F, 1, 0), cv2.Sobel(p.astype(np.float32), cv2.CV_32F, 0, 1)) for p in coons_preds]
    slice_sobel = [np.hypot(cv2.Sobel(s.astype(np.float32), cv2.CV_32F, 1, 0), cv2.Sobel(s.astype(np.float32), cv2.CV_32F, 0, 1)) for s in slices_all]
    coons_canny = [cv2.Canny(np.clip(p, 0, 255).astype(np.uint8), 50, 150).astype(np.float64) for p in coons_preds]
    slice_canny = [cv2.Canny(np.clip(s, 0, 255).astype(np.uint8), 50, 150).astype(np.float64) for s in slices_all]

    # 2D image-processing / texture / keypoint / spectral baselines
    run_sim("raw_NCC_tiled", lambda i, j: pcorr(fence_summary[i], slices_all[j]))
    run_sim("abs_NCC_coons", lambda i, j: pcorr(np.abs(znorm(coons_preds[i])), np.abs(znorm(slices_all[j]))))
    run_sim("Coons2D_flat_NCC", lambda i, j: pcorr(coons_preds[i], slices_all[j]))
    run_sim("Laplace_inpaint_NCC", lambda i, j: pcorr(lap_preds[i], slices_all[j]))
    run_sim("MIND_raw", lambda i, j: -float(np.mean(np.abs(coons_minds[i] - slice_minds[j]))))
    run_sim("MIND_CLAHE", lambda i, j: -float(np.mean(np.abs(coons_cl_minds[i] - slice_cl_minds[j]))))
    run_sim("DoG_CLAHE_NCC", lambda i, j: pcorr(coons_dogs[i], slice_dogs[j]))
    run_sim("Sobel_NCC", lambda i, j: pcorr(coons_sobel[i], slice_sobel[j]))
    run_sim("Canny_NCC", lambda i, j: pcorr(coons_canny[i], slice_canny[j]))
    run_sim("SIFT_BF_ratio", lambda i, j: keypoint_matches(coons_preds[i], slices_all[j], "SIFT"))
    run_sim("ORB_BF_ratio", lambda i, j: keypoint_matches(coons_preds[i], slices_all[j], "ORB"))
    run_sim("SSIM_coons", lambda i, j: float(ssim(coons_preds[i], slices_all[j], data_range=255.0)))

    def ph_sim(i: int, j: int) -> float:
        cps = np.fft.fft2(znorm(coons_preds[i])) * np.conj(np.fft.fft2(znorm(slices_all[j])))
        return float(np.max(np.fft.ifft2(cps / (np.abs(cps) + 1e-8)).real))

    run_sim("PhaseCorr_coons", ph_sim)
    run_sim("MI_hist16", lambda i, j: mutual_info(coons_preds[i], slices_all[j]))

    f_hog = [hog(np.clip(p, 0, 255).astype(np.uint8), pixels_per_cell=(14, 14), cells_per_block=(2, 2)) for p in coons_preds]
    s_hog = [hog(np.clip(s, 0, 255).astype(np.uint8), pixels_per_cell=(14, 14), cells_per_block=(2, 2)) for s in slices_all]
    run_sim("HOG_cosine", lambda i, j: cos_sim(f_hog[i], s_hog[j]))

    f_gab = [gabor_vec(p) for p in coons_preds]
    s_gab = [gabor_vec(s) for s in slices_all]
    run_sim("Gabor_cosine", lambda i, j: cos_sim(f_gab[i], s_gab[j]))

    f_fft = [fft_radial_mag(p) for p in coons_preds]
    s_fft = [fft_radial_mag(s) for s in slices_all]
    run_sim("FFT2D_mag_NCC", lambda i, j: pcorr(f_fft[i], s_fft[j]))

    f_hq = [hist_quantiles(fence_summary[i]) for i in range(n)]
    s_hq = [hist_quantiles(slices_all[j]) for j in range(m)]
    run_sim("quantiles_hist_L1", lambda i, j: -float(np.mean(np.abs(f_hq[i] - s_hq[j]))))

    f_glcm = [glcm_vec(fence_summary[i]) for i in range(n)]
    s_glcm = [glcm_vec(slices_all[j]) for j in range(m)]
    run_sim("GLCM_texture_L1", lambda i, j: -float(np.mean(np.abs(f_glcm[i] - s_glcm[j]))))

    # Boundary, shift, and planar-dip shortcut probes
    dips_15 = [tuple(dip_eig_2d(walls_all[i][k], 1.5, 5.0) for k in ("N", "S", "W", "E")) for i in range(n)]
    planar_preds = [coons_planar_dip(walls_all[i], dips_15[i]) for i in range(n)]

    def b0(i: int, j: int) -> float:
        w, sl = walls_all[i], slices_all[j]
        return (
            pcorr(w["N"][G : B_XY - G, TM], sl[:, 0])
            + pcorr(w["S"][G : B_XY - G, TM], sl[:, -1])
            + pcorr(w["W"][G : B_XY - G, TM], sl[0, :])
            + pcorr(w["E"][G : B_XY - G, TM], sl[-1, :])
        ) / 4.0

    def blin(i: int, j: int) -> float:
        w, sl = walls_all[i], slices_all[j]
        dN, dS, dW, dE = dips_15[i]
        p = 0.5 * (float(np.median(dN[:, TM - 5 : TM + 6])) + float(np.median(dS[:, TM - 5 : TM + 6])))
        q = 0.5 * (float(np.median(dW[:, TM - 5 : TM + 6])) + float(np.median(dE[:, TM - 5 : TM + 6])))
        tN = int(np.clip(round(TM - q * G), 0, B_T - 1))
        tS = int(np.clip(round(TM + q * G), 0, B_T - 1))
        tW = int(np.clip(round(TM - p * G), 0, B_T - 1))
        tE = int(np.clip(round(TM + p * G), 0, B_T - 1))
        return (
            pcorr(w["N"][G : B_XY - G, tN], sl[:, 0])
            + pcorr(w["S"][G : B_XY - G, tS], sl[:, -1])
            + pcorr(w["W"][G : B_XY - G, tW], sl[0, :])
            + pcorr(w["E"][G : B_XY - G, tE], sl[-1, :])
        ) / 4.0

    def blin_local(i: int, j: int) -> float:
        """Per-column linear dip shift along each wall (no global RGT)."""
        w, sl = walls_all[i], slices_all[j]
        dN, dS, dW, dE = dips_15[i]
        idx = np.arange(G, B_XY - G, dtype=np.float64)
        qN = np.median(dW[G : B_XY - G, TM - 5 : TM + 6]) * (1.0 - idx / (B_XY - 1.0)) + np.median(dE[G : B_XY - G, TM - 5 : TM + 6]) * (idx / (B_XY - 1.0))
        pW = np.median(dN[G : B_XY - G, TM - 5 : TM + 6]) * (1.0 - idx / (B_XY - 1.0)) + np.median(dS[G : B_XY - G, TM - 5 : TM + 6]) * (idx / (B_XY - 1.0))
        vN = ndimage.map_coordinates(w["N"], [idx, np.clip(TM - qN * G, 0, B_T - 1)], order=1, mode="nearest")
        vS = ndimage.map_coordinates(w["S"], [idx, np.clip(TM + qN * G, 0, B_T - 1)], order=1, mode="nearest")
        vW = ndimage.map_coordinates(w["W"], [idx, np.clip(TM - pW * G, 0, B_T - 1)], order=1, mode="nearest")
        vE = ndimage.map_coordinates(w["E"], [idx, np.clip(TM + pW * G, 0, B_T - 1)], order=1, mode="nearest")
        return (pcorr(vN, sl[:, 0]) + pcorr(vS, sl[:, -1]) + pcorr(vW, sl[0, :]) + pcorr(vE, sl[-1, :])) / 4.0

    def bsh(i: int, j: int, half_win: int = 40) -> float:
        w, sl = walls_all[i], slices_all[j]
        return (
            sum(
                max(pcorr(wk[G : B_XY - G, tt], b) for tt in range(max(0, TM - half_win), min(B_T, TM + half_win + 1)))
                for wk, b in ((w["N"], sl[:, 0]), (w["S"], sl[:, -1]), (w["W"], sl[0, :]), (w["E"], sl[-1, :]))
            )
            / 4.0
        )

    run_sim("Border1D_zero", b0)
    run_sim("Border1D_lin_dip", blin)
    run_sim("Border1D_lin_dip_col", blin_local)
    run_sim("Coons_planar_dip_NCC", lambda i, j: pcorr(planar_preds[i], slices_all[j]))
    run_sim("Border1D_shift_max12", lambda i, j: bsh(i, j, 12))
    run_sim("Border1D_shift_max40", lambda i, j: bsh(i, j, 40))

    f_str = [strike_pred_angle(w) for w in walls_all]
    s_str = [slice_strike_angle(s) for s in slices_all]
    run_sim("Strike_azimuth_only", lambda i, j: math.cos(2.0 * min(abs(f_str[i] - s_str[j]), math.pi - abs(f_str[i] - s_str[j]))))

    # 0-media & non-spatial metadata/distribution baselines
    f_sz = [(ASSETS_DIR / f"{f}.png").stat().st_size for f in fences]
    s_sz = [(ASSETS_DIR / f"{c}.png").stat().st_size for c in cands]
    run_sim("0media_filesize_L1", lambda i, j: -abs(f_sz[i] - s_sz[j]))
    f_ent = [shannon_entropy(fence_summary[i]) for i in range(n)]
    s_ent = [shannon_entropy(slices_all[j]) for j in range(m)]
    run_sim("0spatial_entropy_L1", lambda i, j: -abs(f_ent[i] - s_ent[j]))
    f_mu = [float(np.mean([walls_all[i][k][:, TM].mean() for k in ("N", "S", "W", "E")])) for i in range(n)]
    s_mu = [float(slices_all[j].mean()) for j in range(m)]
    run_sim("0spatial_mean_L1", lambda i, j: -abs(f_mu[i] - s_mu[j]))

    # Blind bespoke 3D dip-field extrapolation (open-loop RK2 midpoint)
    physics: dict[str, dict[str, object]] = {}
    cfgs = [
        ("RK2_iso_sg1.0_st3.0", 1.0, 3.0, 2.0),
        ("RK2_iso_sg1.5_st5.0", 1.5, 5.0, 2.0),
        ("RK2_iso_sg2.0_st7.0", 2.0, 7.0, 2.0),
        ("RK2_iso_sg1.5_pow1.0", 1.5, 5.0, 1.0),
        ("RK2_aniso_sg1.5_10_3", 1.5, (10.0, 3.0), 2.0),
        ("RK2_aniso_sg2.0_10_3", 2.0, (10.0, 3.0), 2.0),
    ]
    ens_sims = []
    con_sims = []
    for nm, sg, st, pw in cfgs:
        preds = [rk2_midpoint_predict(walls_all[i], TM, sg, st, pw) for i in range(n)]
        sim = np.array([[pcorr(preds[i], slices_all[j]) for j in range(m)] for i in range(n)])
        physics[nm] = eval_matrix(sim, gt_idx, dec_idx)
        ens_sims.append(ds_norm(sim))
        if nm in ("RK2_iso_sg1.5_st5.0", "RK2_iso_sg2.0_st7.0", "RK2_aniso_sg1.5_10_3"):
            p_lo = [rk2_midpoint_predict(walls_all[i], TM - dt_decoy, sg, st, pw) for i in range(n)]
            p_hi = [rk2_midpoint_predict(walls_all[i], TM + dt_decoy, sg, st, pw) for i in range(n)]
            s_lo = np.array([[pcorr(p_lo[i], slices_all[j]) for j in range(m)] for i in range(n)])
            s_hi = np.array([[pcorr(p_hi[i], slices_all[j]) for j in range(m)] for i in range(n)])
            con_sims.append(ds_norm(sim - np.maximum(s_lo, s_hi)))
    physics["RK2_ENS6_ds"] = eval_matrix(sum(ens_sims), gt_idx, dec_idx)
    physics["RK2_ENS3_contrast"] = eval_matrix(sum(con_sims), gt_idx, dec_idx)

    # 100% Walls-Only Blind 3D Periodic-RGT + Coons Solver Parameter-Stability Audit (solution/solve.py)
    rgt_configs = [
        ("RGT_default_sg1.5_st6x3_lt0.12_ls0.03", 1.5, (6.0, 3.0), 0.12, 0.03),
        ("RGT_fine_sg1.0_st4x2_lt0.08_ls0.02", 1.0, (4.0, 2.0), 0.08, 0.02),
        ("RGT_medfine_sg1.2_st5x2.5_lt0.10_ls0.02", 1.2, (5.0, 2.5), 0.10, 0.02),
        ("RGT_coarse_sg2.0_st8x4_lt0.18_ls0.05", 2.0, (8.0, 4.0), 0.18, 0.05),
        ("RGT_iso_sg1.5_st5x5_lt0.12_ls0.03", 1.5, (5.0, 5.0), 0.12, 0.03),
        ("RGT_stiff_sg1.5_st6x3_lt0.25_ls0.06", 1.5, (6.0, 3.0), 0.25, 0.06),
        ("RGT_loose_sg1.5_st6x3_lt0.06_ls0.01", 1.5, (6.0, 3.0), 0.06, 0.01),
    ]
    rgt_stability: dict[str, dict[str, object]] = {}
    default_per_block: list[dict[str, object]] = []

    # Optional per-block true-vs-decoy autocorrelation from raw volume (for reporting only; NEVER used by solver!)
    acs: list[float] = []
    if DEFAULT_SRC_NPY.is_file():
        vol = np.load(DEFAULT_SRC_NPY)
        t0 = int(prov["parameters"]["t0"])
        for f_rec in prov["fences"]:
            x0, y0 = f_rec["block"]["origin_xy"]
            cube = vol[x0 : x0 + B_XY, y0 : y0 + B_XY, t0 : t0 + B_T]
            st_raw = cube[G : B_XY - G, G : B_XY - G, TM].astype(np.float64)
            sd_raw = cube[G : B_XY - G, G : B_XY - G, TM + int(f_rec["decoy_shift"])].astype(np.float64)
            acs.append(pcorr(st_raw, sd_raw))

    for cname, sg, st, lt, ls in rgt_configs:
        pred_t, pred_d, sim_64, sim_off = walls_only_solver.solve_workspace(
            ASSETS_DIR, sg=sg, st=st, lam_t=lt, lam_s2=ls
        )
        joint_hits = sum(1 for fid in fences if pred_t[fid] == gt["mapping"][fid])
        dec_hits = sum(1 for fid in fences if pred_d[fid] == decoy_by_owner[fid])
        ev64 = eval_matrix(sim_64, gt_idx, dec_idx)
        m_dirs = [float(sim_64[i, gt_idx[i]] - sim_64[i, dec_idx[i]]) for i in range(n)]
        m_j2s = [float((sim_64[i, gt_idx[i]] + sim_off[i, dec_idx[i]]) - (sim_64[i, dec_idx[i]] + sim_off[i, gt_idx[i]])) for i in range(n)]
        rgt_stability[cname] = {
            "joint24_true_hits": f"{joint_hits}/{n}",
            "joint24_decoy_hits": f"{dec_hits}/{n}",
            "reward": 1 if joint_hits == n else 0,
            "direct64_hungarian": ev64["hungarian_hits"],
            "pairwise_true_gt_decoy": ev64["pairwise_true_gt_decoy"],
            "min_direct_margin": round(min(m_dirs), 4),
            "min_joint_2x2_margin": round(min(m_j2s), 4),
            "mean_r64_true": ev64["mean_true"],
            "mean_r64_decoy": ev64["mean_decoy"],
        }
        if cname == rgt_configs[0][0]:
            for i, f_rec in enumerate(prov["fences"]):
                ti, di = gt_idx[i], dec_idx[i]
                best_oth = max(float(sim_64[i, j]) for j in range(m) if j not in (ti, di))
                default_per_block.append({
                    "fence_id": f_rec["fence_id"],
                    "grid": f_rec["block"]["grid"],
                    "clip_frac": f_rec["block"]["clip_frac"],
                    "decoy_shift": f_rec["decoy_shift"],
                    "walls_only_r64_true": round(float(sim_64[i, ti]), 4),
                    "walls_only_r64_decoy": round(float(sim_64[i, di]), 4),
                    "walls_only_r64_best_other": round(best_oth, 4),
                    "walls_only_direct_margin": round(m_dirs[i], 4),
                    "walls_only_joint_2x2_margin": round(m_j2s[i], 4),
                    "ac_true_decoy": round(acs[i], 4) if acs else None,
                    "matched_correctly": pred_t[f_rec["fence_id"]] == gt["mapping"][f_rec["fence_id"]],
                })

    rand_perm_prob = 1.0 / math.perm(m, n)
    rand_oracle_pair_prob = 1.0 / (2 ** n)

    print(f"=== NON-RGT CLASSICAL CV, BORDER, PLANAR-DIP & METADATA BASELINES ({len(results)}) ===")
    max_acc = 0.0
    max_2d_acc = 0.0
    linear_dip_names = {"Border1D_lin_dip", "Border1D_lin_dip_col", "Coons_planar_dip_NCC"}
    for name, rec in results.items():
        acc = float(rec["acc"])
        max_acc = max(max_acc, acc)
        if name not in linear_dip_names:
            max_2d_acc = max(max_2d_acc, acc)
        print(f"  {name:24s} | Hung={rec['hungarian_hits']:>5s} ({acc*100:5.1f}%) | top1={rec['top1']:>5s} | pw={rec['pairwise_true_gt_decoy']:>5s} | r={rec['mean_true']:+.3f} vs dec={rec['mean_decoy']:+.3f} | reward={rec['reward']}")
    print(f"Max pure-2D/metadata baseline accuracy: {max_2d_acc*100:.1f}% | Max incl. linear-dip: {max_acc*100:.1f}% | ALL reward=0: {all(r['reward']==0 for r in results.values())}")

    print("\n=== BLIND BESPOKE 3D DIP-FIELD (OPEN-LOOP RK2 MIDPOINT) DIAGNOSTICS ===")
    for name, rec in physics.items():
        acc = float(rec["acc"])
        print(f"  {name:24s} | Hung={rec['hungarian_hits']:>5s} ({acc*100:5.1f}%) | top1={rec['top1']:>5s} | pw={rec['pairwise_true_gt_decoy']:>5s} | r={rec['mean_true']:+.3f} vs dec={rec['mean_decoy']:+.3f} | reward={rec['reward']}")

    print("\n=== 100% WALLS-ONLY 3D PERIODIC-RGT + COONS SOLVER (solution/solve.py, ZERO HIDDEN INTERIOR) ===")
    for cname, rec in rgt_stability.items():
        print(
            f"  {cname:40s} | Joint24={rec['joint24_true_hits']:>5s} (Dec={rec['joint24_decoy_hits']:>5s}) | "
            f"Dir64={rec['direct64_hungarian']:>5s} PW={rec['pairwise_true_gt_decoy']:>5s} | "
            f"min_mDir={rec['min_direct_margin']:+.3f} min_mJ2={rec['min_joint_2x2_margin']:+.3f} | reward={rec['reward']}"
        )

    print("\n=== DEFAULT WALLS-ONLY RGT SOLVER PER-BLOCK BREAKDOWN ===")
    for row in default_per_block:
        ac_s = f"{row['ac_true_decoy']:+.3f}" if row["ac_true_decoy"] is not None else "N/A"
        print(
            f"  {row['fence_id']} grid={row['grid']} dt={row['decoy_shift']:+3d} clip={row['clip_frac']:.3f} | "
            f"r64(T={row['walls_only_r64_true']:+.3f} D={row['walls_only_r64_decoy']:+.3f} O={row['walls_only_r64_best_other']:+.3f}) | "
            f"mDir={row['walls_only_direct_margin']:+.3f} mJ2={row['walls_only_joint_2x2_margin']:+.3f} | ac={ac_s} | ok={row['matched_correctly']}"
        )

    ac_summary = (
        {
            "mean": round(float(np.mean(acs)), 4),
            "std": round(float(np.std(acs)), 4),
            "min": round(float(np.min(acs)), 4),
            "max": round(float(np.max(acs)), 4),
        }
        if acs
        else {}
    )
    print(f"\nPer-block vertical autocorr at dt={dt_decoy}: {ac_summary}")
    print(f"Random-guess P(all {n} exact | 1-of-{m} inj): {rand_perm_prob:.3e}")
    print(f"Random-guess P(all {n} exact | oracle pairs): {rand_oracle_pair_prob:.3e}")

    out = {
        "geometry": "B2_L96_G20_dt28",
        "classical_baselines": results,
        "physics_diagnostics_rk2_midpoint": physics,
        "walls_only_rgt_stability": rgt_stability,
        "walls_only_rgt_per_block": default_per_block,
        "per_block_autocorr_dt28": ac_summary,
        "random_guess_injection_prob": rand_perm_prob,
        "random_guess_oracle_pairs_prob": rand_oracle_pair_prob,
        "max_pure_2d_classical_acc": max_2d_acc,
        "max_non_rgt_acc": max_acc,
        "all_non_rgt_reward_zero": all(r["reward"] == 0 for r in results.values()),
        "walls_only_rgt_configs_passing_12_of_12": sum(1 for r in rgt_stability.values() if r["reward"] == 1),
        "walls_only_rgt_configs_total": len(rgt_stability),
    }
    out_path = TASK_DIR / "authoring" / "baseline_results.json"
    out_path.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {out_path}")


if __name__ == "__main__":
    main()
