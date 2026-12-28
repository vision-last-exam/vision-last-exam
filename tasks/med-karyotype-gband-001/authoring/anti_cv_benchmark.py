#!/usr/bin/env python3
"""Reproducible anti-shortcut & classical-CV red-team suite for med-karyotype-gband-001.

Evaluates 10 non-frontier baselines (zero-shot airgapped morphometry, zero-shot
ISCN 400-band ideogram 1D banding template matching, and leave-one-spread-out
ML classifiers across 60+ geometric, Hu-moment, geodesic medial-axis banding,
and spectral features) directly against the finalized 60 queries in
environment/assets/queries.json and tests/gt.json.
"""

from __future__ import annotations

import json
from collections import Counter, deque
from pathlib import Path

import cv2
import numpy as np
from skimage.morphology import skeletonize
from sklearn.ensemble import ExtraTreesClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.neighbors import KNeighborsClassifier
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

TASK_DIR = Path(__file__).resolve().parent.parent
ASSETS_DIR = TASK_DIR / "environment" / "assets"
GT_PATH = TASK_DIR / "tests" / "gt.json"
OUT_PATH = TASK_DIR / "authoring" / "anti_cv_results.json"

ALL_24 = [str(i) for i in range(1, 23)] + ["X", "Y"]

# Published ISCN haploid relative length (%) and centromeric index p/(p+q)
ISCN_REF = {
    "1": (8.44, 0.48), "2": (8.02, 0.39), "3": (6.83, 0.47),
    "4": (6.30, 0.28), "5": (6.08, 0.27),
    "6": (5.90, 0.38), "7": (5.36, 0.39), "8": (4.93, 0.33), "9": (4.80, 0.35),
    "10": (4.59, 0.31), "11": (4.61, 0.40), "12": (4.66, 0.29),
    "13": (3.74, 0.15), "14": (3.56, 0.16), "15": (3.46, 0.16),
    "16": (3.36, 0.41), "17": (3.25, 0.32), "18": (2.93, 0.27),
    "19": (2.67, 0.45), "20": (2.56, 0.45),
    "21": (1.90, 0.24), "22": (2.04, 0.24),
    "X": (5.12, 0.39), "Y": (2.15, 0.21),
}

# Approximate canonical G-dark band positions along p->q (0..1) from ISCN 400-band ideogram
ISCN_BANDS = {
    "1": [0.12, 0.25, 0.36, 0.52, 0.65, 0.78, 0.90],
    "2": [0.10, 0.22, 0.34, 0.50, 0.64, 0.76, 0.88],
    "3": [0.14, 0.28, 0.42, 0.60, 0.75, 0.88],
    "4": [0.15, 0.38, 0.55, 0.72, 0.88],
    "5": [0.14, 0.45, 0.58, 0.78, 0.90],
    "6": [0.10, 0.30, 0.52, 0.68, 0.84],
    "7": [0.15, 0.32, 0.56, 0.76, 0.88],
    "8": [0.15, 0.48, 0.68, 0.85],
    "9": [0.16, 0.44, 0.66, 0.84],
    "10": [0.16, 0.48, 0.66, 0.84],
    "11": [0.18, 0.52, 0.68, 0.86],
    "12": [0.12, 0.44, 0.62, 0.84],
    "13": [0.50, 0.66, 0.82],
    "14": [0.32, 0.56, 0.84],
    "15": [0.34, 0.52, 0.72],
    "16": [0.24, 0.52, 0.76],
    "17": [0.22, 0.46, 0.78],
    "18": [0.20, 0.48, 0.76],
    "19": [0.50],
    "20": [0.24, 0.68],
    "21": [0.58],
    "22": [0.34, 0.66],
    "X": [0.24, 0.62, 0.82],
    "Y": [0.78, 0.90],
}


def synth_ideogram(cls: str) -> np.ndarray:
    xs = np.linspace(0.0, 1.0, 32)
    prof = np.ones(32, dtype=np.float32)
    for b in ISCN_BANDS[cls]:
        prof -= 0.7 * np.exp(-0.5 * ((xs - b) / 0.065) ** 2)
    return (prof - prof.mean()) / (prof.std() + 1e-5)


def extract_blind_probe_features(gray: np.ndarray, x: int, y: int, fg_global: np.ndarray, cc_lab: np.ndarray, cc_st: np.ndarray, spread_area_sum: float, spread_area_med: float) -> tuple[np.ndarray, np.ndarray, float, float]:
    """Segment the single isolated chromosome containing (x, y) strictly from raw image pixels."""
    H, W = gray.shape
    cc_id = int(cc_lab[y, x])
    if cc_id <= 0:
        # Local fallback around (x, y)
        r0, r1 = max(0, y - 4), min(H, y + 5)
        c0, c1 = max(0, x - 4), min(W, x + 5)
        nz = cc_lab[r0:r1, c0:c1]
        nz = nz[nz > 0]
        cc_id = int(Counter(nz.tolist()).most_common(1)[0][0]) if len(nz) else 0
    assert cc_id > 0, f"Probe ({x},{y}) did not hit a foreground chromosome component!"

    cx, cy, cw, ch, _ = cc_st[cc_id]
    pad = 3
    x1, y1 = max(0, cx - pad), max(0, cy - pad)
    x2, y2 = min(W, cx + cw + pad), min(H, cy + ch + pad)
    crop = gray[y1:y2, x1:x2]
    mask = (cc_lab[y1:y2, x1:x2] == cc_id).astype(np.uint8)
    area = float(mask.sum())

    cnts, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    if cnts:
        c = max(cnts, key=cv2.contourArea)
        perim = float(cv2.arcLength(c, True))
        rw, rh = sorted(cv2.minAreaRect(c)[1])
        solidity = area / max(1.0, cv2.contourArea(cv2.convexHull(c)))
        hu = cv2.HuMoments(cv2.moments(mask)).flatten()
        hu = -np.sign(hu) * np.log10(np.abs(hu) + 1e-12)
    else:
        perim, rw, rh, solidity = 1.0, 1.0, 1.0, 1.0
        hu = np.zeros(7)

    skel = skeletonize(mask > 0)
    spts = np.argwhere(skel)
    pts = np.argwhere(mask > 0)
    arc_len = float(max(len(spts), rh))
    if len(spts) >= 5:
        pt_set = {(int(r), int(c)): i for i, (r, c) in enumerate(spts)}
        adj = [[] for _ in range(len(spts))]
        for i, (r, c) in enumerate(spts):
            for dr in (-1, 0, 1):
                for dc in (-1, 0, 1):
                    if dr == 0 and dc == 0:
                        continue
                    j = pt_set.get((int(r + dr), int(c + dc)))
                    if j is not None:
                        adj[i].append(j)

        def bfs_far(st: int) -> tuple[int, list[int]]:
            dist = [-1] * len(spts)
            prev = [-1] * len(spts)
            dist[st] = 0
            q = deque([st])
            far = st
            while q:
                u = q.popleft()
                far = u
                for v in adj[u]:
                    if dist[v] == -1:
                        dist[v] = dist[u] + 1
                        prev[v] = u
                        q.append(v)
            return far, prev

        u0, _ = bfs_far(0)
        u1, prev = bfs_far(u0)
        path = []
        cur = u1
        while cur != -1:
            path.append(cur)
            cur = prev[cur]
        path = path[::-1]
        if len(path) >= 4:
            pcoords = spts[path].astype(np.float32)
            cum = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(pcoords, axis=0), axis=1))])
            arc_len = float(cum[-1])
            nearest = np.argmin(np.linalg.norm(pts[:, None, :] - pcoords[None, :, :], axis=2), axis=1)
            s_vals = cum[nearest] / max(arc_len, 1e-5)
            vals = crop[pts[:, 0], pts[:, 1]].astype(np.float32)
            prof = np.zeros(32, dtype=np.float32)
            widths = np.zeros(32, dtype=np.float32)
            for b in range(32):
                sel = (s_vals >= b / 32.0) & (s_vals < (b + 1) / 32.0 + (1e-3 if b == 31 else 0.0))
                prof[b] = vals[sel].mean() if sel.any() else vals.mean()
                widths[b] = sel.sum()
        else:
            prof = np.zeros(32, dtype=np.float32)
            widths = np.ones(32, dtype=np.float32)
    else:
        prof = np.zeros(32, dtype=np.float32)
        widths = np.ones(32, dtype=np.float32)

    prof_n = (prof - prof.mean()) / (prof.std() + 1e-5)
    widths_n = widths / (widths.max() + 1e-5)
    c_idx = 4 + int(np.argmin(widths_n[4:28]))
    ci_proxy = min(c_idx, 31 - c_idx) / 31.0
    sym = 0.5 * (prof_n + prof_n[::-1])[:16]
    asym = np.abs(0.5 * (prof_n - prof_n[::-1]))[:16]
    fft_m = np.abs(np.fft.rfft(prof_n))[:12]
    vals = crop[pts[:, 0], pts[:, 1]].astype(np.float32) if len(pts) else np.array([128.0])
    qs = np.percentile(vals, [10, 25, 50, 75, 90])

    rel_area_pct = 200.0 * area / max(spread_area_sum, 1.0)
    feat = np.concatenate([
        [area, perim, rw, rh, arc_len, rw / max(1.0, rh), solidity, ci_proxy,
         area / max(spread_area_sum, 1.0), area / max(spread_area_med, 1.0)],
        qs, hu, sym, asym, fft_m,
    ])
    return feat, prof_n, rel_area_pct, ci_proxy


def main() -> int:
    queries = json.loads((ASSETS_DIR / "queries.json").read_text(encoding="utf-8"))["spreads"]
    gt = json.loads(GT_PATH.read_text(encoding="utf-8"))["spreads"]
    ideo = {c: synth_ideogram(c) for c in ALL_24}

    rows = []
    for sid in sorted(queries.keys()):
        gray = cv2.imread(str(ASSETS_DIR / "spreads" / f"{sid}.png"), cv2.IMREAD_GRAYSCALE)
        bg_p50 = float(np.percentile(gray, 50))
        fg_g = cv2.morphologyEx(
            (gray < min(215, bg_p50 - 28)).astype(np.uint8),
            cv2.MORPH_OPEN,
            np.ones((2, 2), np.uint8),
        )
        _, cc_lab, cc_st, _ = cv2.connectedComponentsWithStats(fg_g, connectivity=8)
        valid_areas = [
            float(cc_st[k, cv2.CC_STAT_AREA])
            for k in range(1, len(cc_st))
            if 120 <= cc_st[k, cv2.CC_STAT_AREA] <= 6500
        ]
        sp_sum = float(sum(valid_areas))
        sp_med = float(np.median(valid_areas))
        for pid in sorted(queries[sid]["probes"].keys()):
            pt = queries[sid]["probes"][pid]
            feat, prof_n, rel_pct, ci = extract_blind_probe_features(
                gray, pt["x"], pt["y"], fg_g, cc_lab, cc_st, sp_sum, sp_med
            )
            rows.append({
                "spread": sid,
                "probe": pid,
                "y": gt[sid][pid],
                "X": feat,
                "prof": prof_n,
                "rel_pct": rel_pct,
                "ci": ci,
            })

    results = []

    # 1. Blind majority-class baseline
    mode_cls = Counter(r["y"] for r in rows).most_common(1)[0][0]
    m_ok = sum(1 for r in rows if r["y"] == mode_cls)
    results.append({"attack": "blind_text_mode_prior", "correct": m_ok, "total": len(rows), "accuracy": round(m_ok / len(rows), 4), "perfect_spreads": 0, "reward": 0})

    # 2. Zero-shot airgapped blind ISCN morphometry (relative area % + centromeric index)
    ok = 0
    for r in rows:
        pred = min(ALL_24, key=lambda c: ((r["rel_pct"] - ISCN_REF[c][0]) / 0.9) ** 2 + ((r["ci"] - ISCN_REF[c][1]) / 0.15) ** 2)
        if pred == r["y"]:
            ok += 1
    results.append({"attack": "airgapped_zeroshot_iscn_morphometry", "correct": ok, "total": len(rows), "accuracy": round(ok / len(rows), 4), "perfect_spreads": 0, "reward": 0})

    # 3. Zero-shot airgapped ISCN 400-band ideogram 1D geodesic banding + morphometry
    ok = 0
    for r in rows:
        p = r["prof"]
        def score_cls(c: str) -> float:
            ip = ideo[c]
            bd = min(float(np.mean((p - ip) ** 2)), float(np.mean((p[::-1] - ip) ** 2)))
            ld = ((r["rel_pct"] - ISCN_REF[c][0]) / 0.9) ** 2
            cd = ((r["ci"] - ISCN_REF[c][1]) / 0.15) ** 2
            return 0.5 * bd + ld + cd
        pred = min(ALL_24, key=score_cls)
        if pred == r["y"]:
            ok += 1
    results.append({"attack": "airgapped_zeroshot_iscn_ideogram_1d_banding", "correct": ok, "total": len(rows), "accuracy": round(ok / len(rows), 4), "perfect_spreads": 0, "reward": 0})

    # 4-9. Leave-One-Spread-Out (LOPO) ML across 66 features (6 classifiers)
    spread_ids = sorted(queries.keys())
    clfs = [
        ("lopo_logistic_regression", lambda: make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000))),
        ("lopo_rbf_svm", lambda: make_pipeline(StandardScaler(), SVC(C=3.0))),
        ("lopo_knn_3", lambda: make_pipeline(StandardScaler(), KNeighborsClassifier(n_neighbors=3))),
        ("lopo_random_forest_400", lambda: RandomForestClassifier(n_estimators=400, random_state=42)),
        ("lopo_extra_trees_400", lambda: ExtraTreesClassifier(n_estimators=400, random_state=42)),
        ("lopo_mlp_128_64", lambda: make_pipeline(StandardScaler(), MLPClassifier(hidden_layer_sizes=(128, 64), max_iter=600, random_state=42))),
    ]
    for cname, fn in clfs:
        ok = 0
        perf = 0
        for sid in spread_ids:
            tr = [r for r in rows if r["spread"] != sid]
            te = [r for r in rows if r["spread"] == sid]
            clf = fn().fit(np.vstack([r["X"] for r in tr]), np.array([r["y"] for r in tr]))
            preds = clf.predict(np.vstack([r["X"] for r in te]))
            sp_ok = sum(1 for p, r in zip(preds, te) if p == r["y"])
            ok += sp_ok
            if sp_ok == len(te):
                perf += 1
        results.append({
            "attack": cname,
            "correct": ok,
            "total": len(rows),
            "accuracy": round(ok / len(rows), 4),
            "perfect_spreads": perf,
            "reward": 1 if ok == len(rows) else 0,
        })

    # 10. Leave-One-Spread-Out flip-invariant 1D geodesic banding + rel_pct 1-NN template matching
    ok = 0
    perf = 0
    for sid in spread_ids:
        tr = [r for r in rows if r["spread"] != sid]
        te = [r for r in rows if r["spread"] == sid]
        sp_ok = 0
        for r in te:
            p = r["prof"]
            best = min(
                tr,
                key=lambda t: min(float(np.mean((p - t["prof"]) ** 2)), float(np.mean((p[::-1] - t["prof"]) ** 2)))
                + 0.35 * (r["rel_pct"] - t["rel_pct"]) ** 2,
            )
            if best["y"] == r["y"]:
                sp_ok += 1
        ok += sp_ok
        if sp_ok == len(te):
            perf += 1
    results.append({
        "attack": "lopo_1d_geodesic_banding_flip_invariant_1nn",
        "correct": ok,
        "total": len(rows),
        "accuracy": round(ok / len(rows), 4),
        "perfect_spreads": perf,
        "reward": 1 if ok == len(rows) else 0,
    })

    OUT_PATH.write_text(json.dumps({"total_probes": len(rows), "feature_dim": int(rows[0]["X"].shape[0]), "attacks": results}, indent=2) + "\n", encoding="utf-8")
    for res in results:
        print(f"  {res['attack']:45s}: {res['correct']:2d}/{res['total']} ({res['accuracy']*100:5.1f}%) | perfect_spreads={res['perfect_spreads']}/10 | reward={res['reward']}")
    assert all(r["reward"] == 0 and r["accuracy"] < 0.75 for r in results), "Anti-CV gate violated!"
    print("\nALL 10 classical-CV & LOPO ML anti-shortcut attacks FAILED (<75% acc, reward=0).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
