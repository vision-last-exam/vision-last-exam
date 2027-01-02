#!/usr/bin/env python3
"""Scripted baselines on the task files.  usage: baselines.py <task dir>
1. unwrap the fisheye onto a level cloud deck for eight heights, correlate with the satellite picture within 4 km of the centre, assign one to one
2. cloud amount only   3. file size only"""
import json, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np, cv2
from scipy.optimize import linear_sum_assignment
K = Path(sys.argv[1]); G = json.load(open(K / "tests/gt.json"))["matches"]; A = K / "environment/assets"; PX = 60.; N = len(G)
SK, SA = sorted(G), sorted(G.values())

def deck(im, H):
    half = min(7000, H * 2.7); n = int(2 * half / PX); g = (np.arange(n) - n / 2 + .5) * PX; X, Y = np.meshgrid(g, -g); q = np.hypot(X, Y) + 1e-3
    z = np.arctan2(q, H); R = 578 * z / (np.pi / 2); u, v = (600 - R * X / q).astype(np.float32), (600 - R * Y / q).astype(np.float32)
    a = im.astype(np.float32); w = np.clip((a[..., 2] / (a[..., 0] + 1) - .55) / .4, 0, 1)     # red / blue
    m = cv2.remap(w, u, v, 1); M = (z < np.radians(70)).astype(np.float32); lum = cv2.remap(a.min(2), u, v, 1)
    return m, M * (1 - cv2.dilate((lum > 250).astype(np.float32), np.ones((5, 5))))

def sat(p):
    a = cv2.imread(str(p)).astype(np.float32); h = int(a.shape[0] * 30 / PX); return np.clip((cv2.resize(a, (h, h), interpolation=cv2.INTER_AREA).min(2) - 90) / 110, 0, 1)

def mncc(S, T, M):
    s = (S.shape[0] + T.shape[0],) * 2; F = lambda x: np.fft.rfft2(x, s); c = lambda a, b: np.fft.irfft2(F(a) * np.conj(F(b)), s); one = np.ones_like(S)
    n = c(one, M).clip(1); st, sm, s2, tm, t2 = c(S, T * M), c(S, M), c(S * S, M), c(one, T * M), c(one, T * T * M)
    q = (st - sm * tm / n) / np.sqrt((s2 - sm ** 2 / n).clip(1e-3) * (t2 - tm ** 2 / n).clip(1e-3)); q[n < .6 * M.sum()] = -1; return q

def row(k):
    im = cv2.imread(str(A / f"{k}.jpg")); D = [deck(im, H) for H in range(1500, 5001, 500)]; out = []
    for s in SA:
        S = sat(A / f"{s}.jpg"); b = -1.
        for T, M in D:
            q = mncc(S, T, M); h = (S.shape[0] - T.shape[0]) // 2; r = int(4000 / PX)
            b = max(b, max(q[(h + y) % q.shape[0], (h + x) % q.shape[1]] for y in range(-r, r + 1, 3) for x in range(-r, r + 1, 3) if y * y + x * x <= r * r))
        out.append(b)
    return out

def score(Q, name):
    r, c = linear_sum_assignment(-Q); print(f"{name}: {sum(G[SK[i]] == SA[j] for i, j in zip(r, c))}/{N}")

if __name__ == "__main__":
    with ProcessPoolExecutor(16) as p: Q = np.array(list(p.map(row, SK)))
    score(Q, "correlation"); Z = (Q - Q.mean(0)) / Q.std(0) + (Q - Q.mean(1, keepdims=True)) / Q.std(1, keepdims=True); score(Z, "correlation, normalised per picture")
    a = np.array([(deck(cv2.imread(str(A / f"{k}.jpg")), 3000)[0]).mean() for k in SK]); b = np.array([sat(A / f"{s}.jpg")[120:380, 120:380].mean() for s in SA])
    rk = lambda x: x.argsort().argsort(); score(-np.abs(rk(a)[:, None] - rk(b)[None]).astype(float), "cloud amount rank")
    a = np.array([(A / f"{k}.jpg").stat().st_size for k in SK]); b = np.array([(A / f"{s}.jpg").stat().st_size for s in SA]); score(-np.abs(rk(a)[:, None] - rk(b)[None]).astype(float), "file size rank")
