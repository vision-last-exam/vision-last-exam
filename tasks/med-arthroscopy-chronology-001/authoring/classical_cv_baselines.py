#!/usr/bin/env python3
"""Comprehensive Classical CV, Bitstream/0-Media, TSP Stitching & LOSO Tabular ML Audit."""

from __future__ import annotations

import json
import subprocess
from itertools import permutations
from pathlib import Path
from typing import Any

import cv2
import numpy as np
from scipy.optimize import linear_sum_assignment
from scipy.stats import kendalltau
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.neighbors import KNeighborsRegressor
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC, SVR

TASK_DIR = Path(__file__).resolve().parent.parent
ASSETS_DIR = TASK_DIR / "environment" / "assets" / "cases"
GT_PATH = TASK_DIR / "tests" / "gt.json"
OUT_JSON = TASK_DIR / "authoring" / "classical_baselines.json"


def load_frames(mp4_path: Path) -> list[np.ndarray]:
    cap = cv2.VideoCapture(str(mp4_path))
    frs: list[np.ndarray] = []
    while True:
        ok, fr = cap.read()
        if not ok:
            break
        frs.append(fr)
    cap.release()
    return frs


def probe_bitstream(mp4_path: Path) -> dict[str, float]:
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "packet=size", "-of", "csv=p=0", str(mp4_path)],
        text=True,
    )
    pkts = [int(x) for x in out.splitlines() if x.strip().isdigit()]
    info = json.loads(
        subprocess.check_output(["ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", str(mp4_path)], text=True)
    )
    return {
        "file_size": float(mp4_path.stat().st_size),
        "nb_packets": float(len(pkts)),
        "pkt_mean": float(np.mean(pkts)) if pkts else 0.0,
        "pkt_std": float(np.std(pkts)) if pkts else 0.0,
        "pkt_max": float(max(pkts)) if pkts else 0.0,
        "duration": float((info.get("format") or {}).get("duration") or 0.0),
    }


def extract_features(mp4_path: Path) -> dict[str, Any]:
    frs = load_frames(mp4_path)
    bs = probe_bitstream(mp4_path)
    yy, xx = np.ogrid[:512, :512]
    mask = ((xx - 256) ** 2 + (yy - 256) ** 2) <= (225**2)
    sample_idx = np.linspace(0, len(frs) - 1, 12, dtype=int)
    s_frs = [frs[i] for i in sample_idx]

    rgb_means, hsv_means, lab_means = [], [], []
    red_diff, red_ratio, spec_frac, blue_frac, sharp_vals, edge_vals = [], [], [], [], [], []
    hists_hsv = []
    for fr in s_frs:
        b, g, r = fr[:, :, 0].astype(np.float32), fr[:, :, 1].astype(np.float32), fr[:, :, 2].astype(np.float32)
        rm, gm, bm = float(r[mask].mean()), float(g[mask].mean()), float(b[mask].mean())
        rgb_means.append([rm, gm, bm])
        red_diff.append(rm - gm)
        red_ratio.append(rm / (rm + gm + bm + 1e-6))
        hsv = cv2.cvtColor(fr, cv2.COLOR_BGR2HSV)
        h, s, v = hsv[:, :, 0], hsv[:, :, 1], hsv[:, :, 2]
        hsv_means.append([float(h[mask].mean()), float(s[mask].mean()), float(v[mask].mean())])
        spec_frac.append(float(np.mean((v[mask] > 215) & (s[mask] < 45))))
        blue_frac.append(float(np.mean((h[mask] >= 75) & (h[mask] <= 135) & (s[mask] > 50))))
        lab = cv2.cvtColor(fr, cv2.COLOR_BGR2LAB)
        lab_means.append([float(lab[:, :, 0][mask].mean()), float(lab[:, :, 1][mask].mean()), float(lab[:, :, 2][mask].mean())])
        gray = cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY)
        sharp_vals.append(float(cv2.Laplacian(gray, cv2.CV_32F)[mask].var()))
        edge_vals.append(float(np.mean(cv2.Canny(gray, 50, 150)[mask] > 0)))
        hist = cv2.calcHist([hsv], [0, 1], mask.astype(np.uint8), [12, 8], [0, 180, 0, 256]).flatten()
        hists_hsv.append(hist / (hist.sum() + 1e-6))

    flow_mags, tdiffs = [], []
    for i in range(len(s_frs) - 1):
        g1 = cv2.resize(cv2.cvtColor(s_frs[i], cv2.COLOR_BGR2GRAY), (128, 128))
        g2 = cv2.resize(cv2.cvtColor(s_frs[i + 1], cv2.COLOR_BGR2GRAY), (128, 128))
        tdiffs.append(float(np.mean(np.abs(g2.astype(np.float32) - g1.astype(np.float32)))))
        fl = cv2.calcOpticalFlowFarneback(g1, g2, None, 0.5, 3, 15, 3, 5, 1.2, 0)
        flow_mags.append(float(np.mean(np.hypot(fl[:, :, 0], fl[:, :, 1]))))

    orb = cv2.ORB_create(nfeatures=300)
    _, d_first = orb.detectAndCompute(cv2.cvtColor(frs[0], cv2.COLOR_BGR2GRAY), mask.astype(np.uint8))
    _, d_last = orb.detectAndCompute(cv2.cvtColor(frs[-1], cv2.COLOR_BGR2GRAY), mask.astype(np.uint8))

    feat_vec = np.concatenate(
        [
            np.mean(rgb_means, axis=0),
            np.std(rgb_means, axis=0),
            np.mean(hsv_means, axis=0),
            np.std(hsv_means, axis=0),
            np.mean(lab_means, axis=0),
            np.std(lab_means, axis=0),
            [
                float(np.mean(red_diff)),
                float(np.mean(red_ratio)),
                float(np.mean(spec_frac)),
                float(np.std(spec_frac)),
                float(np.mean(blue_frac)),
                float(np.max(blue_frac)),
                float(np.mean(sharp_vals)),
                float(np.std(sharp_vals)),
                float(np.mean(edge_vals)),
                float(np.mean(flow_mags)),
                float(np.std(flow_mags)),
                float(np.mean(tdiffs)),
            ],
            np.mean(hists_hsv, axis=0)[:24],
        ]
    )
    return {
        **bs,
        "first_small": cv2.resize(frs[0], (64, 64)).astype(np.float32),
        "last_small": cv2.resize(frs[-1], (64, 64)).astype(np.float32),
        "mean_hist": np.mean(hists_hsv, axis=0),
        "d_first": d_first,
        "d_last": d_last,
        "brightness": float(np.mean([x[2] for x in hsv_means])),
        "red_diff": float(np.mean(red_diff)),
        "red_ratio": float(np.mean(red_ratio)),
        "saturation": float(np.mean([x[1] for x in hsv_means])),
        "blue_frac": float(np.mean(blue_frac)),
        "spec_frac": float(np.mean(spec_frac)),
        "sharpness": float(np.mean(sharp_vals)),
        "edge_dens": float(np.mean(edge_vals)),
        "flow_mag": float(np.mean(flow_mags)),
        "temp_diff": float(np.mean(tdiffs)),
        "feat_vec": feat_vec,
    }


def main() -> int:
    gt = json.loads(GT_PATH.read_text(encoding="utf-8"))
    gt_cases: dict[str, list[str]] = gt["cases"]
    clip_labels: list[str] = gt["expected_clip_ids"]
    cases = sorted(gt_cases.keys())

    feats = {
        (cid, lbl): extract_features(ASSETS_DIR / cid / f"{lbl}.mp4")
        for cid in cases
        for lbl in clip_labels
    }

    bitstream_summary = {
        "unique_file_sizes": sorted({int(feats[(c, l)]["file_size"]) for c in cases for l in clip_labels}),
        "unique_packet_counts": sorted({int(feats[(c, l)]["nb_packets"]) for c in cases for l in clip_labels}),
        "unique_pkt_means": sorted({round(float(feats[(c, l)]["pkt_mean"]), 4) for c in cases for l in clip_labels}),
        "unique_pkt_stds": sorted({round(float(feats[(c, l)]["pkt_std"]), 4) for c in cases for l in clip_labels}),
        "unique_durations": sorted({round(float(feats[(c, l)]["duration"]), 4) for c in cases for l in clip_labels}),
    }

    results: list[dict[str, Any]] = []

    def record(category: str, name: str, pred_orders: dict[str, list[str]]) -> None:
        exact_cases = 0
        pos_hits = 0
        total_pos = 0
        taus = []
        for cid in cases:
            gt_seq = gt_cases[cid]
            pr_seq = pred_orders[cid]
            exact_cases += int(pr_seq == gt_seq)
            pos_hits += sum(1 for a, b in zip(gt_seq, pr_seq) if a == b)
            total_pos += len(gt_seq)
            rank = {x: i for i, x in enumerate(gt_seq)}
            taus.append(float(kendalltau(range(len(gt_seq)), [rank[x] for x in pr_seq]).statistic))
        rew = 1 if exact_cases == len(cases) else 0
        row = {
            "category": category,
            "attack": name,
            "reward": rew,
            "exact_cases": exact_cases,
            "total_cases": len(cases),
            "exact_positions": pos_hits,
            "total_positions": total_pos,
            "position_accuracy": round(pos_hits / total_pos, 4),
            "mean_kendall_tau": round(float(np.mean(taus)), 4),
        }
        results.append(row)
        print(
            f"  [{category:10s}] {name:38s} | reward={rew} | exact={exact_cases}/4 | "
            f"pos={pos_hits:2d}/{total_pos} ({100*pos_hits/total_pos:5.1f}%) | tau={np.mean(taus):+.3f}"
        )

    # 1. Zero-media & Bitstream forensics attacks
    record("0-media", "identity (clip_a..clip_g)", {c: list(clip_labels) for c in cases})
    record("0-media", "reverse (clip_g..clip_a)", {c: list(reversed(clip_labels)) for c in cases})
    for bk in ["file_size", "pkt_mean", "pkt_std", "pkt_max", "duration"]:
        record("bitstream", f"{bk} asc", {c: sorted(clip_labels, key=lambda l: float(feats[(c, l)][bk])) for c in cases})
        record("bitstream", f"{bk} desc", {c: sorted(clip_labels, key=lambda l: float(feats[(c, l)][bk]), reverse=True) for c in cases})

    # 2. Monotonic visual/color/sharpness/optical-flow sorting attacks
    for cue in ["brightness", "red_diff", "red_ratio", "saturation", "blue_frac", "spec_frac", "sharpness", "edge_dens", "flow_mag", "temp_diff"]:
        record("cv_sort", f"{cue} asc", {c: sorted(clip_labels, key=lambda l: float(feats[(c, l)][cue])) for c in cases})
        record("cv_sort", f"{cue} desc", {c: sorted(clip_labels, key=lambda l: float(feats[(c, l)][cue]), reverse=True) for c in cases})

    # 3. Exhaustive 7! = 5040 TSP boundary/continuity attacks
    def tsp_best(cid: str, cost_fn) -> list[str]:
        mat = {(a, b): cost_fn(feats[(cid, a)], feats[(cid, b)]) for a in clip_labels for b in clip_labels if a != b}
        best_p, best_c = list(clip_labels), float("inf")
        for p in permutations(clip_labels):
            c_val = sum(mat[(p[i], p[i + 1])] for i in range(6))
            if c_val < best_c:
                best_c, best_p = c_val, list(p)
        return best_p

    record("7!_tsp", "boundary-frame L2 min", {c: tsp_best(c, lambda a, b: float(np.mean((a["last_small"] - b["first_small"]) ** 2))) for c in cases})
    record("7!_tsp", "HSV-hist chi2 min", {c: tsp_best(c, lambda a, b: float(np.sum((a["mean_hist"] - b["mean_hist"]) ** 2 / (a["mean_hist"] + b["mean_hist"] + 1e-6)))) for c in cases})
    bf = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)

    def orb_cost(a, b) -> float:
        if a["d_last"] is None or b["d_first"] is None:
            return 0.0
        return -float(len(bf.match(a["d_last"], b["d_first"])))

    record("7!_tsp", "ORB boundary matches max", {c: tsp_best(c, orb_cost) for c in cases})

    # 4. Leave-One-Surgery-Out (LOSO) supervised tabular ML attacks
    for mname, factory, mode in [
        ("LOSO Ridge Reg (rank)", lambda: make_pipeline(StandardScaler(), Ridge(alpha=10.0)), "reg"),
        ("LOSO RF Reg (rank)", lambda: RandomForestRegressor(n_estimators=200, random_state=42), "reg"),
        ("LOSO SVR RBF (rank)", lambda: make_pipeline(StandardScaler(), SVR(C=1.0)), "reg"),
        ("LOSO KNN Reg k=3 (rank)", lambda: make_pipeline(StandardScaler(), KNeighborsRegressor(n_neighbors=3)), "reg"),
        ("LOSO LogReg + Hungarian", lambda: make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000)), "cls"),
        ("LOSO RF Clf + Hungarian", lambda: RandomForestClassifier(n_estimators=200, random_state=42), "cls"),
        ("LOSO SVC RBF + Hungarian", lambda: make_pipeline(StandardScaler(), SVC(decision_function_shape="ovr", random_state=42)), "svc"),
    ]:
        preds: dict[str, list[str]] = {}
        for test_c in cases:
            X_tr, y_tr = [], []
            for tr_c in cases:
                if tr_c == test_c:
                    continue
                for st_idx, lbl in enumerate(gt_cases[tr_c]):
                    X_tr.append(feats[(tr_c, lbl)]["feat_vec"])
                    y_tr.append(st_idx)
            X_te = np.array([feats[(test_c, lbl)]["feat_vec"] for lbl in clip_labels])
            clf = factory()
            clf.fit(np.array(X_tr), np.array(y_tr))
            if mode == "reg":
                sc = clf.predict(X_te)
                order = [clip_labels[i] for i in np.argsort(sc)]
            elif mode == "cls":
                probs = clf.predict_proba(X_te)
                r_ind, c_ind = linear_sum_assignment(-np.log(probs + 1e-9))
                order = [""] * 7
                for r, col in zip(r_ind, c_ind):
                    order[col] = clip_labels[r]
            else:
                dec = clf.decision_function(X_te)
                r_ind, c_ind = linear_sum_assignment(-dec)
                order = [""] * 7
                for r, col in zip(r_ind, c_ind):
                    order[col] = clip_labels[r]
            preds[test_c] = order
        record("loso_ml", mname, preds)

    summary = {
        "task_id": "med-arthroscopy-chronology-001",
        "bitstream_forensics": bitstream_summary,
        "total_attacks": len(results),
        "attacks_passed_reward_1": sum(int(r["reward"]) for r in results),
        "max_position_accuracy": max(float(r["position_accuracy"]) for r in results),
        "attacks": results,
    }
    OUT_JSON.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(f"\nSaved {OUT_JSON} | {summary['attacks_passed_reward_1']}/{summary['total_attacks']} passed (all reward=0!)")
    return 0 if summary["attacks_passed_reward_1"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
