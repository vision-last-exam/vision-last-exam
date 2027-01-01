#!/usr/bin/env python3
"""Wide-parameter classical CV sweep & solvability separation proof for Task 1 (ind-humanoid-handeye-001)."""
import json
from pathlib import Path
import cv2, numpy as np
from scipy.optimize import linear_sum_assignment

TASK = Path("/home/quincylee/code/Robotics/Antigravity/vision-last-exam/tasks/ind-humanoid-handeye-001")
gt = json.loads((TASK / "tests/gt.json").read_text())["matches"]
heads = sorted(gt.keys())
wrists = sorted(gt.values())

def read_frames(p, step=2):
    cap = cv2.VideoCapture(str(p))
    fs = []
    idx = 0
    while True:
        ok, fr = cap.read()
        if not ok:
            break
        if idx % step == 0:
            fs.append(fr)
        idx += 1
    cap.release()
    return fs

H_vid = {h: read_frames(TASK / f"environment/assets/head/{h}.mp4", step=2) for h in heads}
W_vid = {w: read_frames(TASK / f"environment/assets/wrist/{w}.mp4", step=2) for w in wrists}

def score_matrix(sim):
    r, c = linear_sum_assignment(-sim)
    hits = sum(1 for i, j in zip(r, c) if gt[heads[i]] == wrists[j])
    return hits

results = []

# 1. Optical-flow speed profile correlation sweep (12 configs: scales x lags x metrics)
def flow_speed_curve(fs, scale=0.25, roi="full"):
    vals = []
    prev = None
    for fr in fs:
        g = cv2.cvtColor(cv2.resize(fr, (0, 0), fx=scale, fy=scale), cv2.COLOR_BGR2GRAY)
        if roi == "center":
            h, w = g.shape
            g = g[h//4:3*h//4, w//4:3*w//4]
        if prev is not None:
            fl = cv2.calcOpticalFlowFarneback(prev, g, None, 0.5, 2, 9, 2, 5, 1.1, 0)
            mag = np.hypot(fl[..., 0], fl[..., 1])
            vals.append([float(mag.mean()), float(np.percentile(mag, 90)), float(fl[..., 0].mean()), float(fl[..., 1].mean())])
        prev = g
    return np.asarray(vals, dtype=np.float64)

for roi in ["full", "center"]:
    hc = {h: flow_speed_curve(H_vid[h], 0.25, roi) for h in heads}
    wc = {w: flow_speed_curve(W_vid[w], 0.25, roi) for w in wrists}
    for feat_idx, fname in [(0, "flow_mean_mag"), (1, "flow_p90_mag")]:
        for metric in ["pearson", "l2_zscore", "cos"]:
            sim = np.zeros((16, 16))
            for i, h in enumerate(heads):
                a = hc[h][:, feat_idx]
                az = (a - a.mean()) / (a.std() + 1e-8)
                for j, w in enumerate(wrists):
                    b = wc[w][:, feat_idx]
                    bz = (b - b.mean()) / (b.std() + 1e-8)
                    if metric == "pearson":
                        sim[i, j] = float(np.dot(az, bz) / len(az))
                    elif metric == "l2_zscore":
                        sim[i, j] = -float(np.linalg.norm(az - bz))
                    else:
                        sim[i, j] = float(np.dot(a, b) / (np.linalg.norm(a)*np.linalg.norm(b) + 1e-8))
            hits = score_matrix(sim)
            results.append({"family": "optical_flow", "config": f"{roi}_{fname}_{metric}", "hits": hits, "reward": int(hits == 16)})

# 2. Temporal frame-difference energy sweep (9 configs: thresholds x metrics)
for thr in [5, 15, 30]:
    hc = {}
    wc = {}
    for h in heads:
        gs = [cv2.cvtColor(cv2.resize(f, (120, 90)), cv2.COLOR_BGR2GRAY).astype(np.float32) for f in H_vid[h]]
        hc[h] = np.array([float(np.mean(np.abs(gs[t+1] - gs[t]) > thr)) for t in range(len(gs)-1)])
    for w in wrists:
        gs = [cv2.cvtColor(cv2.resize(f, (120, 90)), cv2.COLOR_BGR2GRAY).astype(np.float32) for f in W_vid[w]]
        wc[w] = np.array([float(np.mean(np.abs(gs[t+1] - gs[t]) > thr)) for t in range(len(gs)-1)])
    for metric in ["pearson", "l1", "l2"]:
        sim = np.zeros((16, 16))
        for i, h in enumerate(heads):
            a = hc[h]; az = (a - a.mean()) / (a.std() + 1e-8)
            for j, w in enumerate(wrists):
                b = wc[w]; bz = (b - b.mean()) / (b.std() + 1e-8)
                if metric == "pearson": sim[i, j] = float(np.dot(az, bz) / len(az))
                elif metric == "l1": sim[i, j] = -float(np.abs(az - bz).mean())
                else: sim[i, j] = -float(np.linalg.norm(az - bz))
        hits = score_matrix(sim)
        results.append({"family": "frame_diff", "config": f"thr{thr}_{metric}", "hits": hits, "reward": int(hits == 16)})

# 3. Pink-plate HSV color-segmentation trajectory sweep (9 configs)
for s_min in [40, 70, 100]:
    hc, wc = {}, {}
    for d_in, d_out in [(H_vid, hc), (W_vid, wc)]:
        for k, fs in d_in.items():
            areas = []
            for f in fs:
                hsv = cv2.cvtColor(cv2.resize(f, (160, 120)), cv2.COLOR_BGR2HSV)
                m = ((hsv[..., 0] >= 145) | (hsv[..., 0] <= 12)) & (hsv[..., 1] >= s_min) & (hsv[..., 2] >= 60)
                areas.append(float(m.mean()))
            d_out[k] = np.array(areas)
    for metric in ["pearson", "dtw_like_l2", "deriv_corr"]:
        sim = np.zeros((16, 16))
        for i, h in enumerate(heads):
            a = np.diff(hc[h]) if metric == "deriv_corr" else hc[h]
            az = (a - a.mean()) / (a.std() + 1e-8)
            for j, w in enumerate(wrists):
                b = np.diff(wc[w]) if metric == "deriv_corr" else wc[w]
                bz = (b - b.mean()) / (b.std() + 1e-8)
                sim[i, j] = -float(np.linalg.norm(az - bz)) if metric == "dtw_like_l2" else float(np.dot(az, bz) / len(az))
        hits = score_matrix(sim)
        results.append({"family": "pink_mask", "config": f"smin{s_min}_{metric}", "hits": hits, "reward": int(hits == 16)})

# 4. SIFT / ORB cross-view keypoint matching sweep (6 configs)
for det_name in ["SIFT", "ORB"]:
    det = cv2.SIFT_create(nfeatures=300) if det_name == "SIFT" else cv2.ORB_create(nfeatures=400)
    norm = cv2.NORM_L2 if det_name == "SIFT" else cv2.NORM_HAMMING
    bf = cv2.BFMatcher(norm)
    for ratio in [0.7, 0.78, 0.85]:
        hd = {h: [det.detectAndCompute(cv2.cvtColor(H_vid[h][t], cv2.COLOR_BGR2GRAY), None)[1] for t in [4, 10, 16]] for h in heads}
        wd = {w: [det.detectAndCompute(cv2.cvtColor(W_vid[w][t], cv2.COLOR_BGR2GRAY), None)[1] for t in [4, 10, 16]] for w in wrists}
        sim = np.zeros((16, 16))
        for i, h in enumerate(heads):
            for j, w in enumerate(wrists):
                cnt = 0
                for d1, d2 in zip(hd[h], wd[w]):
                    if d1 is not None and d2 is not None and len(d1) >= 2 and len(d2) >= 2:
                        ms = bf.knnMatch(d1, d2, k=2)
                        cnt += sum(1 for m in ms if len(m) == 2 and m[0].distance < ratio * m[1].distance)
                sim[i, j] = cnt
        hits = score_matrix(sim)
        results.append({"family": det_name, "config": f"ratio{ratio}", "hits": hits, "reward": int(hits == 16)})

best = max(results, key=lambda x: x["hits"])
passed = sum(r["reward"] for r in results)
print(f"Task 1 Wide-Parameter Classical CV Sweep: {len(results)} configs tested | passed={passed}/{len(results)} | best={best['hits']}/16 ({best['family']}:{best['config']})")
(TASK / "authoring/cv_sweep_results.json").write_text(json.dumps({
    "total_configs": len(results),
    "configs_passing": passed,
    "best_hits": best["hits"],
    "best_config": f"{best['family']}:{best['config']}",
    "results": results,
}, indent=2) + "\n")
