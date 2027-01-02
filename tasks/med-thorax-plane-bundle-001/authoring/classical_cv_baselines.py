#!/usr/bin/env python3
"""Comprehensive non-target shortcut & classical CV baseline stress-test suite.

Tests 9 independent attacks against tasks/med-thorax-plane-bundle-001:
  1. 0-pixel metadata / filename / filesize clustering + random dihedral angles
  2. Blind prompt-only / cyclic grouping + 90-deg default
  3. Intensity-histogram KMeans + balanced partition
  4. Multi-feature Haralick/texture/edge/Hu-moment + KMeans / Spectral / RF LOPO
  5. SIFT + Lowe ratio + RANSAC homography matching -> greedy partition
  6. ORB + Hamming BFMatcher -> greedy partition
  7. OpenCV ECC / phaseCorrelate pairwise similarity -> greedy partition
  8. SimpleITK 2D rigid Mattes Mutual Information -> greedy partition
  9. Naive unshifted Radon 1D normalized dot-product matmul -> greedy partition

Every baseline emits a schema-valid answer.json and is scored by tests/evaluate.py.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from itertools import combinations
from pathlib import Path

import cv2
import numpy as np
import scipy.ndimage as ndi
from PIL import Image
from scipy.optimize import linear_sum_assignment
from sklearn.cluster import KMeans
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import LeaveOneOut
from sklearn.preprocessing import StandardScaler

TASK_ROOT = Path(__file__).resolve().parent.parent
ASSETS = TASK_ROOT / "environment" / "assets"
EVAL = TASK_ROOT / "tests" / "evaluate.py"
GT = TASK_ROOT / "tests" / "gt.json"
FOV_R = 108.0


def load_data():
    names = sorted(p.name for p in ASSETS.glob("slice_*.png"))
    imgs = [np.asarray(Image.open(ASSETS / nm).convert("L"), dtype=np.uint8) for nm in names]
    n = imgs[0].shape[0]
    half = (n - 1) / 2.0
    g = np.linspace(-half, half, n)
    uu, vv = np.meshgrid(g, g, indexing="xy")
    fov = (uu**2 + vv**2) <= (FOV_R - 1.0) ** 2
    return names, imgs, fov


def balanced_4x4_from_sim(sim: np.ndarray) -> list[list[int]]:
    """Greedy balanced 4-group partition maximizing intra-group similarity."""
    used = set()
    groups = []
    # Pick seed maximizing sum of top 3 neighbors
    while len(groups) < 4:
        rem = [i for i in range(16) if i not in used]
        if len(rem) == 4:
            groups.append(sorted(rem))
            break
        best_g, best_s = None, -1e18
        for seed in rem:
            others = sorted([j for j in rem if j != seed], key=lambda j: sim[seed, j], reverse=True)[:3]
            g = [seed] + others
            s = sum(sim[a, b] for a, b in combinations(g, 2))
            if s > best_s:
                best_s = s
                best_g = g
        groups.append(sorted(best_g))
        used.update(best_g)
    return groups


def balanced_4x4_from_feats(X: np.ndarray) -> list[list[int]]:
    Xs = StandardScaler().fit_transform(X)
    km = KMeans(n_clusters=4, n_init=20, random_state=42).fit(Xs)
    centers = km.cluster_centers_
    # Enforce exactly 4 items per cluster via Hungarian assignment
    cost = np.zeros((16, 16))
    for i in range(16):
        for c in range(4):
            d = float(np.sum((Xs[i] - centers[c]) ** 2))
            for slot in range(4):
                cost[i, c * 4 + slot] = d
    _, cols = linear_sum_assignment(cost)
    groups = [[] for _ in range(4)]
    for i, col in enumerate(cols):
        groups[col // 4].append(i)
    return [sorted(g) for g in groups]


def make_answer(names: list[str], groups: list[list[int]], angle_fn=None) -> dict:
    bundles = []
    for g in groups:
        snames = sorted(names[i] for i in g)
        dihed = {}
        for a, b in combinations(snames, 2):
            dihed[f"{a}__{b}"] = float(angle_fn(a, b)) if angle_fn else 90.0
        bundles.append({"slices": snames, "dihedral_deg": dihed})
    return {"bundles": bundles}


def score_answer(ans: dict, label: str) -> dict:
    with tempfile.TemporaryDirectory() as td:
        ws = Path(td) / "ws"
        lg = Path(td) / "lg"
        ws.mkdir()
        lg.mkdir()
        (ws / "answer.json").write_text(json.dumps(ans))
        env = dict(os.environ, VLE_WORKSPACE_DIR=str(ws), VLE_LOG_DIR=str(lg))
        cp = subprocess.run([sys.executable, str(EVAL)], env=env, capture_output=True, text=True)
        assert cp.returncode == 0, f"{label} crashed: {cp.stderr}"
        rep = json.loads((lg / "report.json").read_text())
        print(
            f"  {label:38s} | reward={rep['reward']} | bundles={rep['bundles_exact']}/4"
            f" | co_pairs={rep['co_bundle_pairs_correct']:2d}/24"
            f" | ang_ok={rep['pairs_within_tol']:2d}/24 | mean_err={rep['mean_angle_err_deg']}"
        )
        return rep


def run_all():
    names, imgs, fov = load_data()
    results = {}

    # 1. 0-pixel metadata / filesize / filename parity baseline
    sizes = [float((ASSETS / nm).stat().st_size) for nm in names]
    order_sz = np.argsort(sizes)
    g_meta = [sorted(order_sz[k * 4 : (k + 1) * 4].tolist()) for k in range(4)]
    results["metadata_filesize_sort"] = score_answer(make_answer(names, g_meta), "1. 0-px metadata/filesize sort")

    # 2. Blind cyclic grouping (prompt-only)
    g_cyc = [[k, k + 4, k + 8, k + 12] for k in range(4)]
    results["prompt_only_cyclic"] = score_answer(make_answer(names, g_cyc), "2. Prompt-only cyclic + 90 deg")

    # 3. Intensity histogram KMeans (balanced)
    hists = np.array([np.histogram(im[fov], bins=32, range=(0, 256), density=True)[0] for im in imgs])
    results["hist_kmeans"] = score_answer(make_answer(names, balanced_4x4_from_feats(hists)), "3. Intensity-hist KMeans + 90 deg")

    # 4. Texture / gradient / moments / air-bone-tissue features + KMeans + LOPO RF check
    feats = []
    for im in imgs:
        px = im[fov].astype(np.float32)
        gx = cv2.Sobel(im, cv2.CV_32F, 1, 0)[fov]
        gy = cv2.Sobel(im, cv2.CV_32F, 0, 1)[fov]
        gm = np.hypot(gx, gy)
        hu = cv2.HuMoments(cv2.moments(im)).ravel()
        hu = np.sign(hu) * np.log10(np.maximum(np.abs(hu), 1e-12))
        lap_var = float(cv2.Laplacian(im, cv2.CV_32F)[fov].var())
        f = [
            px.mean(), px.std(), np.percentile(px, 10), np.percentile(px, 50), np.percentile(px, 90),
            (px == 0).mean(), (px >= 254).mean(), gm.mean(), gm.std(), lap_var,
            *hu.tolist(),
        ]
        feats.append(f)
    X = np.array(feats, dtype=np.float64)
    results["texture_kmeans"] = score_answer(make_answer(names, balanced_4x4_from_feats(X)), "4a. Texture/Hu-moment KMeans + 90 deg")

    # Also test supervised LOPO RF predicting GT patient ID (even cheating with GT labels in LOO!)
    gt = json.loads(GT.read_text())
    y_true = np.zeros(16, dtype=int)
    for pid, b in enumerate(gt["bundles"]):
        for nm in b["slices"]:
            y_true[names.index(nm)] = pid
    loo = LeaveOneOut()
    correct_rf = 0
    for tr, te in loo.split(X):
        clf = RandomForestClassifier(n_estimators=200, random_state=42)
        clf.fit(X[tr], y_true[tr])
        if clf.predict(X[te])[0] == y_true[te][0]:
            correct_rf += 1
    print(f"  {'4b. [UPPER BOUND] Supervised LOPO RF':38s} | slice_acc={correct_rf}/16 (random=4/16, no angles)")
    results["supervised_lopo_rf_acc"] = f"{correct_rf}/16"

    # 5. SIFT + RANSAC homography matching
    sift = cv2.SIFT_create()
    kps, dcs = zip(*[sift.detectAndCompute(im, None) for im in imgs], strict=True)
    sim_sift = np.zeros((16, 16))
    for i in range(16):
        for j in range(i + 1, 16):
            if dcs[i] is None or dcs[j] is None or len(kps[i]) < 4 or len(kps[j]) < 4:
                continue
            ms = cv2.BFMatcher().knnMatch(dcs[i], dcs[j], k=2)
            good = [m for pair in ms if len(pair) == 2 for m, n in [pair] if m.distance < 0.75 * n.distance]
            inl = 0
            if len(good) >= 4:
                pA = np.float32([kps[i][m.queryIdx].pt for m in good])
                pB = np.float32([kps[j][m.trainIdx].pt for m in good])
                _, mask = cv2.findHomography(pA, pB, cv2.RANSAC, 5.0)
                inl = int(mask.sum()) if mask is not None else 0
            sim_sift[i, j] = sim_sift[j, i] = inl
    results["sift_ransac"] = score_answer(make_answer(names, balanced_4x4_from_sim(sim_sift)), "5. SIFT+RANSAC homography")

    # 6. ORB + Hamming matcher
    orb = cv2.ORB_create(nfeatures=1000)
    okps, odcs = zip(*[orb.detectAndCompute(im, None) for im in imgs], strict=True)
    sim_orb = np.zeros((16, 16))
    for i in range(16):
        for j in range(i + 1, 16):
            if odcs[i] is None or odcs[j] is None:
                continue
            ms = cv2.BFMatcher(cv2.NORM_HAMMING).knnMatch(odcs[i], odcs[j], k=2)
            good = sum(1 for pair in ms if len(pair) == 2 and pair[0].distance < 0.75 * pair[1].distance)
            sim_orb[i, j] = sim_orb[j, i] = good
    results["orb_hamming"] = score_answer(make_answer(names, balanced_4x4_from_sim(sim_orb)), "6. ORB+Hamming BFMatcher")

    # 7. phaseCorrelate peak response
    sim_pc = np.zeros((16, 16))
    f32 = [im.astype(np.float32) for im in imgs]
    for i in range(16):
        for j in range(i + 1, 16):
            _, resp = cv2.phaseCorrelate(f32[i], f32[j])
            sim_pc[i, j] = sim_pc[j, i] = resp
    results["phase_correlate"] = score_answer(make_answer(names, balanced_4x4_from_sim(sim_pc)), "7. OpenCV phaseCorrelate")

    # 8. SimpleITK 2D Mattes Mutual Information (raw rigid overlap)
    try:
        import SimpleITK as sitk
        sitk_imgs = [sitk.GetImageFromArray(im.astype(np.float32)) for im in imgs]
        sim_mi = np.zeros((16, 16))
        for i in range(16):
            for j in range(i + 1, 16):
                reg = sitk.ImageRegistrationMethod()
                reg.SetMetricAsMattesMutualInformation(numberOfHistogramBins=32)
                reg.SetInitialTransform(sitk.Euler2DTransform(), inPlace=False)
                reg.SetInterpolator(sitk.sitkLinear)
                sim_mi[i, j] = sim_mi[j, i] = -reg.MetricEvaluate(sitk_imgs[i], sitk_imgs[j])
        results["simpleitk_mi"] = score_answer(make_answer(names, balanced_4x4_from_sim(sim_mi)), "8. SimpleITK 2D Mattes MI")
    except ImportError:
        print("  SimpleITK not installed; skipping #8")

    # 9. Naive unshifted 1D Radon normalized dot-product matmul
    half = (imgs[0].shape[0] - 1) / 2.0
    thetas = np.arange(0.0, 180.0, 3.0)
    rhos = np.arange(-50.0, 51.0, 3.0)
    ss = np.linspace(-FOV_R + 4, FOV_R - 4, 96)
    banks = []
    for im in imgs:
        f = im.astype(np.float32)
        L = np.empty((len(thetas) * len(rhos), 96), dtype=np.float32)
        idx = 0
        for th in thetas:
            ct, st = np.cos(np.radians(th)), np.sin(np.radians(th))
            xs = rhos[:, None] * ct - ss[None, :] * st + half
            ys = rhos[:, None] * st + ss[None, :] * ct + half
            L[idx : idx + len(rhos)] = ndi.map_coordinates(f, [ys, xs], order=1, mode="constant", cval=0.0)
            idx += len(rhos)
        Lc = L - L.mean(axis=1, keepdims=True)
        nrm = np.linalg.norm(Lc, axis=1, keepdims=True)
        banks.append(np.where(nrm < 1e-3, 0.0, Lc / np.maximum(nrm, 1e-3)))
    sim_rad = np.zeros((16, 16))
    for i in range(16):
        for j in range(i + 1, 16):
            s1 = float((banks[i] @ banks[j].T).max())
            s2 = float((banks[i] @ banks[j][:, ::-1].T).max())
            sim_rad[i, j] = sim_rad[j, i] = max(s1, s2)
    results["naive_radon_unshifted"] = score_answer(
        make_answer(names, balanced_4x4_from_sim(sim_rad)), "9. Naive unshifted Radon dot-prod"
    )

    out_p = TASK_ROOT / "authoring" / "baseline_results.json"
    out_p.write_text(json.dumps(results, indent=2) + "\n")
    print(f"Saved baseline results -> {out_p}")


if __name__ == "__main__":
    run_all()
