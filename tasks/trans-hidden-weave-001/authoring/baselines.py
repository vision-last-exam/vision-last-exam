#!/usr/bin/env python3
"""Scripted matching on the task videos.  usage: baselines.py <task dir>
The script is given a perfect list of crossings (from the truth) at both lines, so detection costs it nothing. It compares body colour and size,
aligns each lane in order, then assigns the leftovers across lanes. All settings are scored with the truth, so the best row is an upper bound."""
import itertools, json, sys
from pathlib import Path
import numpy as np, av, cv2
from scipy.optimize import linear_sum_assignment

K = Path(sys.argv[1]); R = json.load(open(K / "authoring/all_vehicles.json")); CAL = json.load(open(K / "authoring/calib.json"))
GEO = {"a": ("7", 540., 190), "b": ("2", 1680., 100)}; LX = {1: 6.9, 2: 18.7, 3: 30.0, 4: 41.2, 5: 52.9}

def r2i(k, lx, ly):
    a = (lx - 30) / 30; b = (ly - k["Y0"]) / k["S"]; return np.array([1, a, b, a * b, b * b, a * a, b * b * a, b ** 3]) @ np.array(k["P"])

F = {c: np.array([x.to_ndarray(format="rgb24") for x in av.open(str(K / f"environment/assets/camera_{c}.mp4")).decode(video=0)]) for c in "ab"}
BG = {c: np.median(F[c][::25], 0).astype(int) for c in F}

def feat(c, t, lane):
    k, y, top = GEO[c]; x0, y0 = r2i(CAL[k], LX[lane], y - 7.5); y0 -= top; out = []
    for d in (-2, 0, 2):
        f = F[c][min(len(F[c]) - 1, max(0, int(round(t * 10)) + d))]; m = (np.abs(f.astype(int) - BG[c]).max(2) > 32).astype(np.uint8)
        m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((5, 7))); n, L, st, ce = cv2.connectedComponentsWithStats(m); ok = [j for j in range(1, n) if st[j, 4] > 200]
        if not ok: continue
        q = L == min(ok, key=lambda j: np.hypot(ce[j][0] - x0, ce[j][1] - y0)); w = np.zeros_like(q); w[max(0, int(y0) - 16):int(y0) + 16, max(0, int(x0) - 30):int(x0) + 30] = 1; q &= w
        if q.sum() < 80: continue
        lab = cv2.cvtColor(f, cv2.COLOR_RGB2LAB)[q].astype(float); hsv = cv2.cvtColor(f, cv2.COLOR_RGB2HSV)[q].astype(float)
        out.append(np.r_[np.percentile(lab[:, 0], [10, 30, 50, 70, 90]), np.percentile(lab[:, 1], [20, 50, 80]), np.percentile(lab[:, 2], [20, 50, 80]), np.sqrt(q.sum()), hsv[:, 1].mean()])
    return np.mean(out, 0) if out else np.full(13, np.nan)

N = len(R); fa, fb = (np.array([feat(c, r["time_" + c], r["lane_" + c]) for r in R]) for c in "ab")
for f in (fa, fb): f -= np.nanmean(f, 0); f /= np.nanstd(f, 0)
D = np.nan_to_num(np.nanmean((fa[:, None] - fb[None]) ** 2, 2), nan=2.); dt = np.array([[q["time_b"] - r["time_a"] for q in R] for r in R]); med = np.median(np.diag(dt))
ok = (dt > .5 * med) & (dt < 1.9 * med); print(N, "vehicles; nearest appearance right:", round(float((np.where(ok, D, 99).argmin(1) == np.arange(N)).mean()), 2))
best = []; truth = {i for i, r in enumerate(R) if r["lane_a"] != r["lane_b"]}
for gap, wt in itertools.product((.3, .5, .8, 1.2, 2), (0, .01, .03)):
    C = np.where(ok, D + wt * abs(dt - med), 99); m = {}
    for l in range(1, 6):
        I = [i for i in range(N) if R[i]["lane_a"] == l]; J = sorted((j for j in range(N) if R[j]["lane_b"] == l), key=lambda j: R[j]["time_b"]); M = np.zeros((len(I) + 1, len(J) + 1)); M[:, 0] = gap / 2 * np.arange(len(I) + 1); M[0] = gap / 2 * np.arange(len(J) + 1); B = np.zeros(M.shape, int)
        for x in range(1, len(I) + 1):
            for y in range(1, len(J) + 1):
                o = (M[x - 1, y - 1] + C[I[x - 1], J[y - 1]], M[x - 1, y] + gap / 2, M[x, y - 1] + gap / 2); B[x, y] = int(np.argmin(o)); M[x, y] = min(o)
        x, y = len(I), len(J)
        while x and y:
            if B[x, y] == 0: m[I[x - 1]] = J[y - 1]; x -= 1; y -= 1
            elif B[x, y] == 1: x -= 1
            else: y -= 1
    a = [i for i in range(N) if i not in m]; b = [j for j in range(N) if j not in set(m.values())]
    if a and b:
        for x, y in zip(*linear_sum_assignment(C[np.ix_(a, b)])):
            if C[a[x], b[y]] < 50: m[a[x]] = b[y]
    listed = {i for i, j in m.items() if R[i]["lane_a"] != R[j]["lane_b"]}; best.append((sum(i == j for i, j in m.items()), sum(1 for i in listed & truth if m[i] == i), len(listed), gap, wt))
for v, h, n, gap, wt in sorted(best, reverse=True)[:3]: print(f"vehicles right {v}/{N}, lane changers right {h}/{len(truth)} among {n} listed (gap {gap}, time weight {wt})")
