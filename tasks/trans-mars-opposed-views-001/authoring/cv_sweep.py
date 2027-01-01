#!/usr/bin/env python3
"""Wide-parameter classical CV anti-shortcut sweep for trans-mars-opposed-views-001 (36 configs, N=18)."""
import json
from pathlib import Path
import cv2, numpy as np
from scipy.optimize import linear_sum_assignment

TASK = Path(__file__).resolve().parent.parent
gt = json.loads((TASK / "tests/gt.json").read_text())["matches"]
fronts = sorted(gt.keys())
rears = sorted(gt.values())
N = len(fronts)

F_im = {f: cv2.imread(str(TASK / f"environment/assets/front/{f}.jpg")) for f in fronts}
R_im = {r: cv2.imread(str(TASK / f"environment/assets/rear/{r}.jpg")) for r in rears}

def crop_ground(im, mode):
    h, w = im.shape[:2]
    if mode == "full": return im
    if mode == "center_ground": return im[int(h*0.32):int(h*0.82), int(w*0.20):int(w*0.85)]
    return im[int(h*0.25):int(h*0.75), int(w*0.15):int(w*0.88)]

def score_sim(sim):
    r, c = linear_sum_assignment(-sim)
    return sum(1 for i, j in zip(r, c) if gt[fronts[i]] == rears[j])

results = []
for cspace in ["BGR", "HSV", "LAB"]:
    for crop_mode in ["full", "center_ground", "mid_ground"]:
        fh, rh = {}, {}
        for f in fronts:
            im = crop_ground(F_im[f], crop_mode)
            cv = im if cspace == "BGR" else cv2.cvtColor(im, cv2.COLOR_BGR2HSV if cspace == "HSV" else cv2.COLOR_BGR2LAB)
            hvec = np.concatenate([cv2.calcHist([cv], [c], None, [32], [0, 256]).ravel() for c in range(3)])
            fh[f] = hvec / (np.linalg.norm(hvec) + 1e-8)
        for r in rears:
            im = crop_ground(R_im[r], crop_mode)
            cv = im if cspace == "BGR" else cv2.cvtColor(im, cv2.COLOR_BGR2HSV if cspace == "HSV" else cv2.COLOR_BGR2LAB)
            hvec = np.concatenate([cv2.calcHist([cv], [c], None, [32], [0, 256]).ravel() for c in range(3)])
            rh[r] = hvec / (np.linalg.norm(hvec) + 1e-8)
        for metric in ["cosine", "chi2"]:
            sim = np.zeros((N, N))
            for i, f in enumerate(fronts):
                for j, r in enumerate(rears):
                    if metric == "cosine": sim[i, j] = float(np.dot(fh[f], rh[r]))
                    else:
                        a, b = fh[f], rh[r]
                        sim[i, j] = -float(np.sum((a - b) ** 2 / (a + b + 1e-8)))
            hits = score_sim(sim)
            results.append({"family": f"hist_{cspace}", "config": f"{crop_mode}_{metric}", "matched": hits, "reward": int(hits == N)})

for det_name in ["SIFT", "ORB"]:
    det = cv2.SIFT_create(nfeatures=250) if det_name == "SIFT" else cv2.ORB_create(nfeatures=300)
    bf = cv2.BFMatcher(cv2.NORM_L2 if det_name == "SIFT" else cv2.NORM_HAMMING)
    for xform in ["direct", "hflip", "rot180"]:
        fd = {f: det.detectAndCompute(cv2.resize(cv2.cvtColor(crop_ground(F_im[f], "center_ground"), cv2.COLOR_BGR2GRAY), (320, 240)), None)[1] for f in fronts}
        rd = {}
        for r in rears:
            g = cv2.resize(cv2.cvtColor(crop_ground(R_im[r], "center_ground"), cv2.COLOR_BGR2GRAY), (320, 240))
            if xform == "hflip": g = cv2.flip(g, 1)
            elif xform == "rot180": g = cv2.rotate(g, cv2.ROTATE_180)
            rd[r] = det.detectAndCompute(g, None)[1]
        for ratio in [0.75, 0.85]:
            sim = np.zeros((N, N))
            for i, f in enumerate(fronts):
                for j, r in enumerate(rears):
                    d1, d2 = fd[f], rd[r]
                    cnt = 0
                    if d1 is not None and d2 is not None and len(d1) >= 2 and len(d2) >= 2:
                        ms = bf.knnMatch(d1, d2, k=2)
                        cnt = sum(1 for m in ms if len(m) == 2 and m[0].distance < ratio * m[1].distance)
                    sim[i, j] = cnt
            hits = score_sim(sim)
            results.append({"family": det_name, "config": f"{xform}_r{ratio}", "matched": hits, "reward": int(hits == N)})

for xform in ["direct", "hflip", "rot180"]:
    for feat in ["gray_ncc", "sobel_ncc"]:
        sim = np.zeros((N, N))
        f_arr, r_arr = {}, {}
        for f in fronts:
            g = cv2.resize(cv2.cvtColor(crop_ground(F_im[f], "center_ground"), cv2.COLOR_BGR2GRAY), (160, 120)).astype(np.float32)
            if feat == "sobel_ncc": g = np.hypot(cv2.Sobel(g, cv2.CV_32F, 1, 0), cv2.Sobel(g, cv2.CV_32F, 0, 1))
            f_arr[f] = (g - g.mean()) / (g.std() + 1e-8)
        for r in rears:
            g = cv2.resize(cv2.cvtColor(crop_ground(R_im[r], "center_ground"), cv2.COLOR_BGR2GRAY), (160, 120)).astype(np.float32)
            if xform == "hflip": g = cv2.flip(g, 1)
            elif xform == "rot180": g = cv2.rotate(g, cv2.ROTATE_180)
            if feat == "sobel_ncc": g = np.hypot(cv2.Sobel(g, cv2.CV_32F, 1, 0), cv2.Sobel(g, cv2.CV_32F, 0, 1))
            r_arr[r] = (g - g.mean()) / (g.std() + 1e-8)
        for i, f in enumerate(fronts):
            for j, r in enumerate(rears):
                sim[i, j] = float(np.mean(f_arr[f] * r_arr[r]))
        hits = score_sim(sim)
        results.append({"family": "template_ncc", "config": f"{xform}_{feat}", "matched": hits, "reward": int(hits == N)})

best = max(results, key=lambda x: x["matched"])
passed = sum(r["reward"] for r in results)
print(f"PR #588 v3 Wide-Parameter Classical CV Sweep: {len(results)} configs tested | passed={passed}/{len(results)} | best={best['matched']}/{N} ({best['family']}:{best['config']})")
(TASK / "authoring/cv_sweep_results.json").write_text(json.dumps({
    "total_configs": len(results),
    "configs_passing": passed,
    "best_matched": best["matched"],
    "total_pairs": N,
    "best_config": f"{best['family']}:{best['config']}",
    "results": results,
}, indent=2) + "\n")
