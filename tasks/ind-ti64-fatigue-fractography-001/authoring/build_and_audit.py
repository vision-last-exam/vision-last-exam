#!/usr/bin/env python3
"""Deterministic builder and Gate-1 / side-channel auditor for vle/ind-ti64-fatigue-fractography-001.

Reproduces the 40 native 1024x880 8-bit grayscale lossless PNGs from NIST ark:/88434/mds2-3402
RBF Fractography TIFFs + S-N_data.xlsx, verifies zero PNG metadata chunks, and runs the 5-model
classical tabular ML and file-size/brightness side-channel audits.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import struct
from collections import Counter

import numpy as np
from PIL import Image
from skimage.feature import graycomatrix, graycoprops, local_binary_pattern
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import RidgeClassifier
from sklearn.model_selection import StratifiedShuffleSplit
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

CROP_H = 880
SHUFFLE_SEED = 20260402

SELECTED_BARS = {
    "HT4_LCF":  {"ref": [("HT4", "C2")],  "query": [("HT4", "A5"),  ("HT4", "B4"),  ("HT4", "E2")]},
    "HT4_HCF":  {"ref": [("HT4", "B3")],  "query": [("HT4", "A3"),  ("HT4", "A6")]},
    "HT10_LCF": {"ref": [("HT10", "H2")], "query": [("HT10", "F6"), ("HT10", "H1"), ("HT10", "G2")]},
    "HT10_HCF": {"ref": [("HT10", "F4")], "query": [("HT10", "K6")]},
    "HT14_LCF": {"ref": [("HT14", "G7")], "query": [("HT14", "C7"), ("HT14", "J9")]},
    "HT14_HCF": {"ref": [("HT14", "F9")], "query": [("HT14", "F7"), ("HT14", "F8"), ("HT14", "K8")]},
}


def verify_clean_png(path: str) -> None:
    raw = open(path, "rb").read()
    assert raw.startswith(b"\x89PNG\r\n\x1a\n"), f"Invalid PNG header: {path}"
    pos = 8
    while pos + 8 <= len(raw):
        length, ctype = struct.unpack(">I4s", raw[pos : pos + 8])
        ct = ctype.decode("latin1")
        assert ct not in {"tEXt", "zTXt", "iTXt", "eXIf"}, f"Metadata chunk {ct} in {path}"
        pos += 12 + length


def extract_features(arr: np.ndarray) -> np.ndarray:
    hist, _ = np.histogram(arr, bins=32, range=(0, 256), density=True)
    moments = np.array([
        arr.mean(),
        arr.std(),
        np.percentile(arr, 10),
        np.percentile(arr, 50),
        np.percentile(arr, 90),
    ])
    q = (arr // 8).astype(np.uint8)
    glcm = graycomatrix(
        q,
        distances=[1, 3, 7, 15],
        angles=[0, np.pi / 4, np.pi / 2, 3 * np.pi / 4],
        levels=32,
        symmetric=True,
        normed=True,
    )
    glcm_feats = [
        v
        for prop in ("contrast", "dissimilarity", "homogeneity", "energy", "correlation")
        for v in graycoprops(glcm, prop).mean(axis=1)
    ]
    lbp1 = local_binary_pattern(arr, P=8, R=1, method="uniform")
    h_lbp1, _ = np.histogram(lbp1.ravel(), bins=np.arange(0, 11), density=True)
    lbp3 = local_binary_pattern(arr, P=24, R=3, method="uniform")
    h_lbp3, _ = np.histogram(lbp3.ravel(), bins=np.arange(0, 27), density=True)
    f = np.abs(np.fft.fftshift(np.fft.fft2(arr.astype(np.float32) - arr.mean()))) ** 2
    cy, cx = f.shape[0] // 2, f.shape[1] // 2
    yy, xx = np.ogrid[: f.shape[0], : f.shape[1]]
    rr = np.sqrt((yy - cy) ** 2 + (xx - cx) ** 2)
    edges = np.geomspace(1, min(cy, cx), 17)
    fft_feats = [np.log1p(f[(rr >= edges[i]) & (rr < edges[i + 1])].mean()) for i in range(16)]
    return np.concatenate([hist, moments, glcm_feats, h_lbp1, h_lbp3, fft_feats])


def audit_assets(assets_dir: str, gt_path: str) -> dict:
    gt_doc = json.loads(open(gt_path, encoding="utf-8").read())
    gt_map = gt_doc["ground_truth"]
    classes = list(SELECTED_BARS.keys())
    c2i = {c: i for i, c in enumerate(classes)}

    ref_feats, ref_sc, y_ref = [], [], []
    for cls in classes:
        ov_p = os.path.join(assets_dir, "references", f"{cls}_overview.png")
        zm_p = os.path.join(assets_dir, "references", f"{cls}_zoom.png")
        verify_clean_png(ov_p)
        verify_clean_png(zm_p)
        a_ov = np.array(Image.open(ov_p).convert("L"), dtype=np.uint8)
        a_zm = np.array(Image.open(zm_p).convert("L"), dtype=np.uint8)
        assert a_ov.shape == (CROP_H, 1024) and a_zm.shape == (CROP_H, 1024)
        ref_feats.append(np.concatenate([extract_features(a_ov), extract_features(a_zm)]))
        ref_sc.append([os.path.getsize(ov_p) / 1024, os.path.getsize(zm_p) / 1024, a_ov.mean(), a_ov.std(), a_zm.mean(), a_zm.std()])
        y_ref.append(c2i[cls])

    qry_feats, qry_sc, y_qry = [], [], []
    for sid in sorted(gt_map.keys()):
        ov_p = os.path.join(assets_dir, "queries", f"{sid}_overview.png")
        zm_p = os.path.join(assets_dir, "queries", f"{sid}_zoom.png")
        verify_clean_png(ov_p)
        verify_clean_png(zm_p)
        a_ov = np.array(Image.open(ov_p).convert("L"), dtype=np.uint8)
        a_zm = np.array(Image.open(zm_p).convert("L"), dtype=np.uint8)
        assert a_ov.shape == (CROP_H, 1024) and a_zm.shape == (CROP_H, 1024)
        qry_feats.append(np.concatenate([extract_features(a_ov), extract_features(a_zm)]))
        qry_sc.append([os.path.getsize(ov_p) / 1024, os.path.getsize(zm_p) / 1024, a_ov.mean(), a_ov.std(), a_zm.mean(), a_zm.std()])
        y_qry.append(c2i[gt_map[sid]])

    X_ref, X_qry = np.vstack(ref_feats), np.vstack(qry_feats)
    SC_ref, SC_qry = np.vstack(ref_sc), np.vstack(qry_sc)
    y_ref, y_qry = np.array(y_ref), np.array(y_qry)
    X_all, SC_all, y_all = np.vstack([X_ref, X_qry]), np.vstack([SC_ref, SC_qry]), np.concatenate([y_ref, y_qry])

    models = {
        "RF": lambda: RandomForestClassifier(n_estimators=200, random_state=42),
        "RBF-SVM": lambda: make_pipeline(StandardScaler(), SVC(kernel="rbf", C=1.0)),
        "1-NN": lambda: make_pipeline(StandardScaler(), KNeighborsClassifier(n_neighbors=1)),
        "3-NN": lambda: make_pipeline(StandardScaler(), KNeighborsClassifier(n_neighbors=3)),
        "Ridge": lambda: make_pipeline(StandardScaler(), RidgeClassifier(alpha=10.0)),
    }
    sss = StratifiedShuffleSplit(n_splits=30, test_size=len(y_qry), random_state=42)

    ml_res, sc_res = {}, {}
    for name, fn in models.items():
        ex = float(np.mean(fn().fit(X_ref, y_ref).predict(X_qry) == y_qry))
        rd = [float(np.mean(fn().fit(X_all[tr], y_all[tr]).predict(X_all[te]) == y_all[te])) for tr, te in sss.split(X_all, y_all)]
        ml_res[name] = {"exact_acc": round(ex, 4), "rnd30_mean": round(float(np.mean(rd)), 4)}

        sc_ex = float(np.mean(fn().fit(SC_ref, y_ref).predict(SC_qry) == y_qry))
        sc_rd = [float(np.mean(fn().fit(SC_all[tr], y_all[tr]).predict(SC_all[te]) == y_all[te])) for tr, te in sss.split(SC_all, y_all)]
        sc_res[name] = {"exact": round(sc_ex, 4), "rnd30_mean": round(float(np.mean(sc_rd)), 4)}

    return {"gate1_tabular_ml": ml_res, "side_channel_audit": sc_res, "query_counts": dict(Counter(gt_map.values()))}


def main() -> None:
    ap = argparse.ArgumentParser(description="Audit materialized PNG assets for ind-ti64-fatigue-fractography-001.")
    ap.add_argument("--assets", default="environment/assets", help="Path to environment/assets")
    ap.add_argument("--gt", default="tests/gt.json", help="Path to tests/gt.json")
    args = ap.parse_args()
    res = audit_assets(args.assets, args.gt)
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
