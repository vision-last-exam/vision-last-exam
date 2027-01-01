#!/usr/bin/env python3
"""Offline integrity and 17-baseline audit script for phys-solar-cme-eruption-001."""

from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

import cv2
import numpy as np
from PIL import Image
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, balanced_accuracy_score
from sklearn.model_selection import LeaveOneOut
from sklearn.neighbors import KNeighborsClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

CLASSES = ["confined", "eruptive_NE", "eruptive_NW", "eruptive_SE", "eruptive_SW"]
C2I = {c: i for i, c in enumerate(CLASSES)}


def vec_to_quad(vx: float, vy: float) -> str:
    if vx < 0 and vy < 0:
        return "eruptive_NE"
    if vx >= 0 and vy < 0:
        return "eruptive_NW"
    if vx < 0 and vy >= 0:
        return "eruptive_SE"
    return "eruptive_SW"


def main() -> None:
    task_dir = Path(__file__).resolve().parent.parent
    cases_dir = task_dir / "environment" / "assets" / "cases"
    gt_map = json.loads((task_dir / "tests" / "gt.json").read_text(encoding="utf-8"))["predictions"]

    total_bytes = 0
    for cid in sorted(gt_map.keys()):
        for k in range(6):
            p = cases_dir / cid / f"frame_{k}.png"
            assert p.is_file(), f"missing {p}"
            total_bytes += p.stat().st_size
            im = Image.open(p)
            assert im.size == (512, 512) and im.mode == "L", f"bad image {p}: {im.size} {im.mode}"
            assert im.info == {}, f"unexpected PNG metadata in {p}: {im.info}"
            arr = np.array(im)
            cnr_means = [float(arr[:24, :24].mean()), float(arr[:24, -24:].mean()),
                         float(arr[-24:, :24].mean()), float(arr[-24:, -24:].mean())]
            assert min(cnr_means) > 25.0, f"dark off-limb corner detected in {p}: {cnr_means}"
    print(f"[OK] Verified 90 PNGs ({total_bytes / 1024 / 1024:.2f} MiB), 0 metadata, all 4 corners on-disk.")

    yy, xx = np.mgrid[:512, :512]
    dx_g, dy_g = xx - 256.0, yy - 256.0
    rad = np.hypot(dx_g, dy_g)
    ux, uy = dx_g / (rad + 1e-3), dy_g / (rad + 1e-3)
    qmasks = {
        "eruptive_NE": (dx_g < 0) & (dy_g < 0) & (rad > 25),
        "eruptive_NW": (dx_g >= 0) & (dy_g < 0) & (rad > 25),
        "eruptive_SE": (dx_g < 0) & (dy_g >= 0) & (rad > 25),
        "eruptive_SW": (dx_g >= 0) & (dy_g >= 0) & (rad > 25),
    }

    x_all, y_all, cm = [], [], []
    for cid in sorted(gt_map.keys()):
        imgs = np.stack([np.array(Image.open(cases_dir / cid / f"frame_{k}.png"), dtype=np.float32) for k in range(6)])
        m0 = np.median(imgs[0])
        nimgs = np.stack([im * (m0 / (np.median(im) + 1e-6)) for im in imgs])
        d50 = nimgs[5] - nimgs[0]
        dim_w = np.maximum(0.0, -d50 - 10.0) * (rad > 20)
        dim_vx = float((dx_g * dim_w).sum() / (dim_w.sum() + 1e-6))
        dim_vy = float((dy_g * dim_w).sum() / (dim_w.sum() + 1e-6))
        pos_w = np.maximum(0.0, d50 - 12.0) * (rad > 35)
        pos_vx = float((dx_g * pos_w).sum() / (pos_w.sum() + 1e-6))
        pos_vy = float((dy_g * pos_w).sum() / (pos_w.sum() + 1e-6))
        abs_w = np.maximum(0.0, np.abs(d50) - 12.0) * (rad > 30)
        abs_vx = float((dx_g * abs_w).sum() / (abs_w.sum() + 1e-6))
        abs_vy = float((dy_g * abs_w).sum() / (abs_w.sum() + 1e-6))
        fx_sum = np.zeros((512, 512), dtype=np.float32)
        fy_sum = np.zeros((512, 512), dtype=np.float32)
        for k in range(5):
            fl = cv2.calcOpticalFlowFarneback(
                np.clip(nimgs[k], 0, 255).astype(np.uint8),
                np.clip(nimgs[k + 1], 0, 255).astype(np.uint8),
                None, 0.5, 3, 15, 3, 5, 1.2, 0,
            )
            fx_sum += fl[..., 0]
            fy_sum += fl[..., 1]
        fl_vx, fl_vy = float(fx_sum[rad > 25].mean()), float(fy_sum[rad > 25].mean())
        fl_rad = fx_sum * ux + fy_sum * uy
        sec_dim = {q: float((d50[m] < -12.0).mean()) for q, m in qmasks.items()}
        sec_pos = {q: float((d50[m] > 15.0).mean()) for q, m in qmasks.items()}
        sec_out = {q: float(fl_rad[m].mean()) for q, m in qmasks.items()}
        dim_area = float((d50 < -12.0).mean())
        pos_area = float((d50 > 20.0).mean())
        sat_area = float((imgs[3] > 235).mean() + (imgs[5] > 235).mean())
        rms = float(np.sqrt(np.mean(np.diff(nimgs, axis=0) ** 2)))
        (sdx, sdy), _ = cv2.phaseCorrelate(nimgs[0], nimgs[5])
        x_all.append([
            dim_area, pos_area, sat_area, rms, math.hypot(sdx, sdy),
            dim_vx, dim_vy, pos_vx, pos_vy, abs_vx, abs_vy, fl_vx, fl_vy,
            sec_dim["eruptive_NE"], sec_dim["eruptive_NW"], sec_dim["eruptive_SE"], sec_dim["eruptive_SW"],
            sec_pos["eruptive_NE"], sec_pos["eruptive_NW"], sec_pos["eruptive_SE"], sec_pos["eruptive_SW"],
            sec_out["eruptive_NE"], sec_out["eruptive_NW"], sec_out["eruptive_SE"], sec_out["eruptive_SW"],
        ])
        y_all.append(C2I[gt_map[cid]])
        cm.append({
            "dim_area": dim_area, "pos_area": pos_area, "fl_mag": math.hypot(fl_vx, fl_vy),
            "dim_q": vec_to_quad(dim_vx, dim_vy), "pos_q": vec_to_quad(pos_vx, pos_vy),
            "abs_q": vec_to_quad(abs_vx, abs_vy), "fl_q": vec_to_quad(fl_vx, fl_vy),
            "sec_dim_q": max(sec_dim, key=sec_dim.get),
            "sec_pos_q": max(sec_pos, key=sec_pos.get),
            "sec_out_q": max(sec_out, key=sec_out.get),
        })

    dim_q25 = np.percentile([c["dim_area"] for c in cm], 27)
    pos_q25 = np.percentile([c["pos_area"] for c in cm], 27)
    fl_q25 = np.percentile([c["fl_mag"] for c in cm], 27)
    dir_preds = {
        "B0_majority_prior": [C2I["confined"] for _ in cm],
        "B1_dim_centroid_vec": [C2I[c["dim_q"]] for c in cm],
        "B2_dim_centroid_gated": [C2I["confined"] if c["dim_area"] <= dim_q25 else C2I[c["dim_q"]] for c in cm],
        "B3_bright_wave_vec": [C2I[c["pos_q"]] for c in cm],
        "B4_bright_wave_gated": [C2I["confined"] if c["pos_area"] <= pos_q25 else C2I[c["pos_q"]] for c in cm],
        "B5_optflow_mean_vec": [C2I[c["fl_q"]] for c in cm],
        "B6_optflow_gated": [C2I["confined"] if c["fl_mag"] <= fl_q25 else C2I[c["fl_q"]] for c in cm],
        "B7_sector_dim_argmax": [C2I["confined"] if c["dim_area"] <= dim_q25 else C2I[c["sec_dim_q"]] for c in cm],
        "B7b_sector_dim_thr05": [C2I["confined"] if c["dim_area"] < 0.05 else C2I[c["sec_dim_q"]] for c in cm],
        "B8_sector_bright_argmax": [C2I["confined"] if c["pos_area"] <= pos_q25 else C2I[c["sec_pos_q"]] for c in cm],
        "B9_sector_outflow_argmax": [C2I["confined"] if c["fl_mag"] <= fl_q25 else C2I[c["sec_out_q"]] for c in cm],
        "B10_absdiff_centroid_vec": [C2I[c["abs_q"]] for c in cm],
    }
    x_arr, y_arr = np.array(x_all), np.array(y_all)
    for name, preds in dir_preds.items():
        acc = accuracy_score(y_arr, preds)
        assert acc < 0.30, f"{name} exceeded 30%: {acc}"
        print(f"  {name:26s} | acc={acc * 100:5.1f}% | bacc={balanced_accuracy_score(y_arr, preds) * 100:5.1f}%")

    ml_models = [
        ("ML1_LOO_LogReg25", lambda: LogisticRegression(max_iter=1000)),
        ("ML2_LOO_RF25", lambda: RandomForestClassifier(n_estimators=100, random_state=42)),
        ("ML3_LOO_SVC_RBF25", lambda: SVC(kernel="rbf")),
        ("ML4_LOO_KNN3_25", lambda: KNeighborsClassifier(n_neighbors=3)),
        ("ML5_LOO_GBDT25", lambda: GradientBoostingClassifier(n_estimators=50, random_state=42)),
    ]
    loo = LeaveOneOut()
    for name, mk in ml_models:
        preds = []
        for tr, te in loo.split(x_arr):
            sc = StandardScaler().fit(x_arr[tr])
            clf = mk().fit(sc.transform(x_arr[tr]), y_arr[tr])
            preds.append(int(clf.predict(sc.transform(x_arr[te]))[0]))
        acc = accuracy_score(y_arr, preds)
        assert acc < 0.30, f"{name} exceeded 30%: {acc}"
        print(f"  {name:26s} | acc={acc * 100:5.1f}% | bacc={balanced_accuracy_score(y_arr, preds) * 100:5.1f}%")
    print("[OK] All 17 classical, directional, and supervised LOO ML baselines verified < 30%.")


if __name__ == "__main__":
    main()
