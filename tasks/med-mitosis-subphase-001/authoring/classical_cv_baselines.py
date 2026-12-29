#!/usr/bin/env python3
"""Classical CV, morphometry, texture, stain-shortcut, and LOPO-ML attack suite
for med-mitosis-subphase-001.

Verifies that 26 diverse non-VLM / classical computer-vision and supervised
leave-one-plate-out (LOPO) ML baselines all fail strict binary grading (reward=0)
and remain strictly below 75% per-query accuracy, and that plate/color-only
baselines perform at random chance (~25%).
"""

from __future__ import annotations

import json
import os
import sys
import warnings
from collections import Counter

warnings.filterwarnings("ignore")

import cv2
import numpy as np
from skimage.feature import graycomatrix, graycoprops, hog, local_binary_pattern
from skimage.filters import gabor, sato
from skimage.measure import label, moments_hu, regionprops
from sklearn.discriminant_analysis import LinearDiscriminantAnalysis
from sklearn.ensemble import (
    AdaBoostClassifier,
    ExtraTreesClassifier,
    GradientBoostingClassifier,
    RandomForestClassifier,
)
from sklearn.linear_model import LogisticRegression, RidgeClassifier
from sklearn.naive_bayes import GaussianNB
from sklearn.neighbors import KNeighborsClassifier
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

TASK_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS_DIR = os.path.join(TASK_DIR, "environment", "assets")
GT_PATH = os.path.join(TASK_DIR, "tests", "gt.json")
QUERIES_PATH = os.path.join(ASSETS_DIR, "queries.json")
OUT_PATH = os.path.join(TASK_DIR, "authoring", "classical_cv_results.json")

# Ruifrok-Johnston H&E optical density stain deconvolution matrix
M_HE = np.array(
    [
        [0.650, 0.704, 0.286],
        [0.072, 0.990, 0.105],
        [0.268, 0.570, 0.776],
    ],
    dtype=np.float64,
)
M_HE = M_HE / np.linalg.norm(M_HE, axis=1, keepdims=True)
M_INV = np.linalg.inv(M_HE)


def extract_crop(img: np.ndarray, cx: int, cy: int, size: int) -> np.ndarray:
    h, w = img.shape[:2]
    half = size // 2
    x0, y0 = cx - half, cy - half
    x1, y1 = x0 + size, y0 + size
    crop = img[max(0, y0) : min(h, y1), max(0, x0) : min(w, x1)]
    pad_l, pad_t = max(0, -x0), max(0, -y0)
    pad_r, pad_b = max(0, x1 - w), max(0, y1 - h)
    if pad_l or pad_t or pad_r or pad_b:
        crop = cv2.copyMakeBorder(crop, pad_t, pad_b, pad_l, pad_r, cv2.BORDER_REFLECT_101)
    return crop


def extract_full_features(img: np.ndarray, cx: int, cy: int) -> np.ndarray:
    crop64 = extract_crop(img, cx, cy, 64)
    crop48 = extract_crop(img, cx, cy, 48)
    od = -np.log(np.clip(crop64.astype(np.float64) / 255.0, 1e-4, 1.0))
    stains = od.reshape(-1, 3) @ M_INV.T
    hem = stains[:, 0].reshape(64, 64)
    eos = stains[:, 1].reshape(64, 64)

    gray64 = cv2.cvtColor(crop64, cv2.COLOR_RGB2GRAY).astype(np.float64)
    hsv64 = cv2.cvtColor(crop64, cv2.COLOR_RGB2HSV).astype(np.float64)
    lab64 = cv2.cvtColor(crop64, cv2.COLOR_RGB2LAB).astype(np.float64)
    R = crop64[:, :, 0].astype(np.float64)
    G = crop64[:, :, 1].astype(np.float64)
    B = crop64[:, :, 2].astype(np.float64)
    br = (100.0 * B) / (1.0 + R + G) * (256.0 / (1.0 + R + G + B))

    feats: list[float] = []
    yy, xx = np.mgrid[0:64, 0:64]
    rr = np.hypot(xx - 31.5, yy - 31.5)
    m_in = rr <= 16
    m_mid = (rr > 16) & (rr <= 28)

    # 1. Color, optical-density H&E, Blue-Ratio, Lab, HSV center-surround stats (66 dims)
    for arr in [R, G, B, gray64, hem, eos, br, lab64[:, :, 0], lab64[:, :, 1], lab64[:, :, 2], hsv64[:, :, 1]]:
        feats.extend(
            [
                float(arr[m_in].mean()),
                float(arr[m_in].std()),
                float(np.percentile(arr[m_in], 10)),
                float(np.percentile(arr[m_in], 90)),
                float(arr[m_mid].mean()),
                float(arr[m_in].mean() - arr[m_mid].mean()),
            ]
        )

    # 2. Multi-threshold connected-component morphometry on Hematoxylin (40 dims)
    hem48 = hem[8:56, 8:56]
    h_norm = (hem48 - hem48.min()) / (np.ptp(hem48) + 1e-6)
    for q in [75, 85, 90, 93]:
        bw = (h_norm >= np.percentile(h_norm, q)).astype(np.uint8)
        bw = cv2.morphologyEx(bw, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))
        cprops = [
            p
            for p in regionprops(label(bw))
            if p.area >= 6 and np.hypot(p.centroid[0] - 24, p.centroid[1] - 24) <= 20
        ]
        cprops.sort(key=lambda p: -p.area)
        n_cc = len(cprops)
        tot_area = sum(p.area for p in cprops)
        if n_cc >= 1:
            p0 = cprops[0]
            ecc0 = float(p0.eccentricity)
            sol0 = float(p0.solidity)
            ar0 = float(p0.axis_major_length / (p0.axis_minor_length + 1e-3))
            ext0 = float(p0.extent)
            perim0 = float(p0.perimeter / (np.sqrt(p0.area) + 1e-3))
        else:
            ecc0 = sol0 = ar0 = ext0 = perim0 = 0.0
        d12 = (
            float(
                np.hypot(
                    cprops[0].centroid[0] - cprops[1].centroid[0],
                    cprops[0].centroid[1] - cprops[1].centroid[1],
                )
            )
            if n_cc >= 2
            else 0.0
        )
        ratio12 = float(cprops[1].area / (cprops[0].area + 1e-3)) if n_cc >= 2 else 0.0
        ratio13 = float(cprops[2].area / (cprops[0].area + 1e-3)) if n_cc >= 3 else 0.0
        feats.extend([float(n_cc), float(tot_area), ecc0, sol0, ar0, ext0, perim0, d12, ratio12, ratio13])

    # 3. Hu moments on hematoxylin map (7 dims)
    hu = moments_hu(h_norm)
    feats.extend((-np.sign(hu) * np.log10(np.abs(hu) + 1e-12)).tolist())

    # 4. Rotational FFT harmonics k=1..6 around center (6 dims)
    thetas = np.arctan2(yy - 31.5, xx - 31.5)
    ring = (rr >= 4) & (rr <= 22)
    prof = np.array(
        [
            hem[ring & (thetas >= -np.pi + 2 * np.pi * b / 36) & (thetas < -np.pi + 2 * np.pi * (b + 1) / 36)].mean()
            for b in range(36)
        ]
    )
    fft_mag = np.abs(np.fft.rfft(prof - prof.mean()))
    feats.extend((fft_mag / (fft_mag.sum() + 1e-6))[1:7].tolist())

    # 5. GLCM Haralick texture (10 dims)
    g48 = cv2.cvtColor(crop48, cv2.COLOR_RGB2GRAY)
    glcm = graycomatrix(
        (g48 // 8).astype(np.uint8),
        distances=[1, 3],
        angles=[0, np.pi / 4, np.pi / 2, 3 * np.pi / 4],
        levels=32,
        symmetric=True,
        normed=True,
    )
    for prop in ["contrast", "dissimilarity", "homogeneity", "energy", "correlation"]:
        vals = graycoprops(glcm, prop)
        feats.extend([float(vals.mean()), float(vals.std())])

    # 6. LBP uniform histogram (10 dims)
    lbp = local_binary_pattern(g48, P=8, R=1, method="uniform")
    feats.extend(np.histogram(lbp.ravel(), bins=10, range=(0, 10), density=True)[0].tolist())

    # 7. Gabor oriented filter bank + Sato ridge filter (9 dims)
    g64u = gray64 / 255.0
    for freq in [0.15, 0.30]:
        resps = [
            np.abs(gabor(g64u, frequency=freq, theta=th)[0])[m_in].mean()
            for th in [0, np.pi / 4, np.pi / 2, 3 * np.pi / 4]
        ]
        feats.extend([float(np.mean(resps)), float(np.std(resps)), float(np.max(resps) - np.min(resps))])
    sat = sato(1.0 - g64u, sigmas=[1, 2, 3], black_ridges=False)
    feats.extend([float(sat[m_in].mean()), float(sat[m_in].max()), float(sat[m_in].std())])

    # 8. HOG summary statistics (4 dims)
    hvec = hog(g48, orientations=6, pixels_per_cell=(16, 16), cells_per_block=(1, 1), feature_vector=True)
    feats.extend([float(hvec.mean()), float(hvec.std()), float(np.max(hvec)), float(np.percentile(hvec, 90))])

    return np.array(feats, dtype=np.float64)


def extract_color_plate_features(img: np.ndarray, cx: int, cy: int) -> np.ndarray:
    crop64 = extract_crop(img, cx, cy, 64)
    p_rgb = img.reshape(-1, 3)
    c_rgb = crop64.reshape(-1, 3)
    return np.array(
        [
            p_rgb[:, 0].mean(),
            p_rgb[:, 1].mean(),
            p_rgb[:, 2].mean(),
            p_rgb[:, 0].std(),
            p_rgb[:, 1].std(),
            p_rgb[:, 2].std(),
            c_rgb[:, 0].mean(),
            c_rgb[:, 1].mean(),
            c_rgb[:, 2].mean(),
        ],
        dtype=np.float64,
    )


def main() -> int:
    queries_doc = json.load(open(QUERIES_PATH, "r", encoding="utf-8"))
    gt_doc = json.load(open(GT_PATH, "r", encoding="utf-8"))
    classes = list(gt_doc["valid_classes"])
    gt_answers = dict(gt_doc["answers"])
    queries = list(queries_doc["queries"])

    plate_imgs: dict[str, np.ndarray] = {}
    for q in queries:
        rel = q["plate"]
        if rel not in plate_imgs:
            bgr = cv2.imread(os.path.join(ASSETS_DIR, rel))
            if bgr is None:
                raise FileNotFoundError(rel)
            plate_imgs[rel] = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)

    X_full = np.vstack([extract_full_features(plate_imgs[q["plate"]], q["x"], q["y"]) for q in queries])
    X_color = np.vstack([extract_color_plate_features(plate_imgs[q["plate"]], q["x"], q["y"]) for q in queries])
    X_morph = X_full[:, 66:119]
    X_tex = X_full[:, 119:]
    y = np.array([classes.index(gt_answers[q["query_id"]]) for q in queries])
    plates = np.array([q["plate"] for q in queries])
    uniq_plates = sorted(set(plates))

    def score_preds(name: str, family: str, preds: np.ndarray) -> dict:
        correct = int((preds == y).sum())
        exact_plates = sum(1 for p in uniq_plates if np.all(preds[plates == p] == y[plates == p]))
        reward = 1 if correct == len(y) else 0
        return {
            "attack": name,
            "family": family,
            "accuracy": round(correct / len(y), 4),
            "correct": correct,
            "total": len(y),
            "exact_plates": exact_plates,
            "total_plates": len(uniq_plates),
            "reward": reward,
        }

    results = []

    # Rule-based zero-training baselines (3 attacks)
    maj = Counter(y).most_common(1)[0][0]
    results.append(score_preds("Rule-Majority", "rule", np.full_like(y, maj)))

    p_cc = []
    for i in range(len(queries)):
        ncc = X_full[i, 76]
        ecc = X_full[i, 78]
        sol = X_full[i, 79]
        halo = X_full[i, 23]
        if halo > -12 and sol > 0.85:
            p_cc.append(0)
        elif ncc >= 3:
            p_cc.append(3)
        elif ncc == 2:
            p_cc.append(2)
        elif ecc > 0.78:
            p_cc.append(1)
        else:
            p_cc.append(0)
    results.append(score_preds("Rule-CC+Ecc+Halo", "rule", np.array(p_cc)))

    p_fft = []
    for i in range(len(queries)):
        k1, k2, k3, k4 = X_full[i, 113:117]
        ncc = X_full[i, 86]
        if k3 + k4 > 0.38:
            p_fft.append(3)
        elif k2 > 0.30 and ncc >= 2:
            p_fft.append(2)
        elif k2 > 0.30:
            p_fft.append(1)
        else:
            p_fft.append(0)
    results.append(score_preds("Rule-AngularFFT", "rule", np.array(p_fft)))

    # 23 supervised LOPO-ML attacks (stain-only, morph-only, texture-only, full 152-D)
    lopo_specs = [
        ("LOPO-ColorPlate-LogReg", "shortcut_check", make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000)), X_color),
        ("LOPO-ColorPlate-RF", "shortcut_check", RandomForestClassifier(n_estimators=200, random_state=42), X_color),
        ("LOPO-Morph-LogReg", "morphometry", make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000, C=0.5)), X_morph),
        ("LOPO-Morph-SVM-RBF", "morphometry", make_pipeline(StandardScaler(), SVC(kernel="rbf", C=1.0)), X_morph),
        ("LOPO-Morph-RF", "morphometry", RandomForestClassifier(n_estimators=300, random_state=42), X_morph),
        ("LOPO-Tex-LogReg", "texture", make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000, C=0.5)), X_tex),
        ("LOPO-Tex-SVM-RBF", "texture", make_pipeline(StandardScaler(), SVC(kernel="rbf", C=1.0)), X_tex),
        ("LOPO-Tex-RF", "texture", RandomForestClassifier(n_estimators=300, random_state=42), X_tex),
        ("LOPO-Full-LogReg-L2", "full_152d", make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000, C=0.3)), X_full),
        ("LOPO-Full-LogReg-L1", "full_152d", make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000, C=0.5, solver="saga", l1_ratio=1.0, random_state=42)), X_full),
        ("LOPO-Full-Ridge", "full_152d", make_pipeline(StandardScaler(), RidgeClassifier(alpha=10.0)), X_full),
        ("LOPO-Full-LDA", "full_152d", make_pipeline(StandardScaler(), LinearDiscriminantAnalysis()), X_full),
        ("LOPO-Full-GaussianNB", "full_152d", make_pipeline(StandardScaler(), GaussianNB()), X_full),
        ("LOPO-Full-SVM-Linear", "full_152d", make_pipeline(StandardScaler(), SVC(kernel="linear", C=0.1)), X_full),
        ("LOPO-Full-SVM-RBF", "full_152d", make_pipeline(StandardScaler(), SVC(kernel="rbf", C=1.0)), X_full),
        ("LOPO-Full-SVM-Poly", "full_152d", make_pipeline(StandardScaler(), SVC(kernel="poly", degree=2, C=1.0)), X_full),
        ("LOPO-Full-kNN-3", "full_152d", make_pipeline(StandardScaler(), KNeighborsClassifier(n_neighbors=3)), X_full),
        ("LOPO-Full-kNN-5", "full_152d", make_pipeline(StandardScaler(), KNeighborsClassifier(n_neighbors=5, weights="distance")), X_full),
        ("LOPO-Full-RF-300", "full_152d", RandomForestClassifier(n_estimators=300, random_state=42), X_full),
        ("LOPO-Full-ExtraTrees", "full_152d", ExtraTreesClassifier(n_estimators=300, random_state=42), X_full),
        ("LOPO-Full-GBDT", "full_152d", GradientBoostingClassifier(n_estimators=100, max_depth=3, random_state=42), X_full),
        ("LOPO-Full-AdaBoost", "full_152d", AdaBoostClassifier(n_estimators=100, random_state=42), X_full),
        ("LOPO-Full-MLP-64", "full_152d", make_pipeline(StandardScaler(), MLPClassifier(hidden_layer_sizes=(64,), max_iter=500, random_state=42)), X_full),
    ]

    for name, fam, clf, X in lopo_specs:
        preds = np.zeros_like(y)
        for p in uniq_plates:
            tr = plates != p
            te = plates == p
            clf.fit(X[tr], y[tr])
            preds[te] = clf.predict(X[te])
        results.append(score_preds(name, fam, preds))

    results.sort(key=lambda r: (-r["accuracy"], r["attack"]))
    max_acc = results[0]["accuracy"]
    max_reward = max(r["reward"] for r in results)
    color_max = max(r["accuracy"] for r in results if r["family"] == "shortcut_check")

    summary = {
        "task_id": "med-mitosis-subphase-001",
        "num_attacks": len(results),
        "feature_dims": {"full": int(X_full.shape[1]), "morph": int(X_morph.shape[1]), "texture": int(X_tex.shape[1]), "color_plate": int(X_color.shape[1])},
        "max_accuracy": max_acc,
        "max_attack": results[0]["attack"],
        "max_reward": max_reward,
        "max_color_plate_shortcut_accuracy": color_max,
        "all_failed_binary": max_reward == 0,
        "all_below_75pct": max_acc < 0.75,
        "attacks": results,
    }
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)
        f.write("\n")

    print(f"Evaluated {len(results)} classical CV / LOPO-ML attacks:")
    for r in results:
        print(f"  {r['attack']:<26} {r['accuracy']*100:5.1f}% ({r['correct']:2d}/{r['total']}) exact_plates={r['exact_plates']:2d}/{r['total_plates']} reward={r['reward']}")
    print(f"MAX={results[0]['attack']} ({max_acc*100:.1f}%), color_shortcut_max={color_max*100:.1f}%, all_failed={max_reward==0}")
    assert max_reward == 0 and max_acc < 0.75 and color_max <= 0.35
    return 0


if __name__ == "__main__":
    sys.exit(main())
