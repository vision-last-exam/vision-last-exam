#!/usr/bin/env python3
"""Build the sheet, the speed recordings and the ground truth from the public tablet records.

Data: Zvoncakova et al., "Multimodal Czech online handwriting and cognitive data from children with and
without handwriting disabilities", Zenodo record 21236910, CC BY 4.0. Changes made: eight drawings centred,
shifted and overlaid as constant-width ink; pen speed computed from the lightly smoothed pen positions.

usage: build_assets.py DiaGraMo.zip TASK_DIR [--check]
--check also matches every recording against the known pen paths (the solvability evidence in the PR).
Selection rule and seed were fixed before the draw; the sheet was drawn once. No solver output is read.
"""
import csv, json, re, sys, zipfile
from pathlib import Path
import cv2, numpy as np
from scipy.ndimage import gaussian_filter1d as G
from scipy.optimize import linear_sum_assignment

K, T, SEED, PPM, H = 8, 12, 20270301, 12, .005  # people, seconds, seed, pixels per mm, resampling step (s)
HELD_OUT = 30                                     # people excluded from the draw (reserved for matcher calibration)
N = int(T / H)


def records(path):
    """One-stroke 'combined loops' drawings (tasks 11 and 14), keyed by person."""
    z = zipfile.ZipFile(path); out = {}
    names = sorted(n for n in z.namelist() if n.endswith(".svc") and re.search(r"TSK(5|6|7|8|9|10|11|12|13|14)\(", n))
    for f in (f for k in range(12) for f in names[k::12]):
        if not re.search(r"TSK1[14]\(", f): continue
        try: d = np.array([l.split()[:7] for l in z.read(f).decode().splitlines()[1:] if len(l.split()) >= 7], float)
        except ValueError: continue
        if len(d) < 50: continue
        p = np.flatnonzero(d[:, 3] > 0)
        if len(p) < 50 or (np.diff(p) > 1).any(): continue
        d = d[p][:, [0, 1, 2]]
        if T + 1.5 < d[-1, 2] - d[0, 2] < 60: out.setdefault(f.split("/")[-2], []).append(d)
    return out


def resample(d):
    t, u = np.unique(d[:, 2] - d[0, 2], return_index=True); g = np.arange(0, t[-1], H)
    return np.interp(g, t, d[u, 0]), np.interp(g, t, d[u, 1])


def speed(d):
    x, y = (G(a, 2) for a in resample(d)); return np.hypot(np.gradient(x, H), np.gradient(y, H))


def ink(x, y):
    l = np.r_[0, np.cumsum(np.hypot(np.diff(x), np.diff(y)))]; k, i = np.unique(l, return_index=True)
    u = np.arange(0, l[-1], .05); return np.c_[G(np.interp(u, k, x[i]), 4), G(np.interp(u, k, y[i]), 4)]


def main():
    P = records(sys.argv[1]); out = Path(sys.argv[2]); ids = sorted(P)
    pool = [ids[i] for i in np.random.default_rng(777).permutation(len(ids))[HELD_OUT:]]
    rng = np.random.default_rng(SEED); chosen = []
    for i in rng.permutation(len(pool)):
        r = P[pool[i]]; d = r[rng.integers(len(r))]; v = speed(d)
        moving = np.r_[0, np.cumsum(v > 10)] * H; a = np.arange(40, len(v) - N - 40)
        a = a[moving[a + N] - moving[a] >= 10]           # pen faster than 10 mm/s for at least 10 of the 12 s
        if len(a): chosen.append((d, v, int(rng.choice(a))))
        if len(chosen) == K: break
    q = []
    for d, _, _ in chosen:
        x, y = resample(d); q.append(np.c_[x - (x.max() + x.min()) / 2, -(y - (y.max() + y.min()) / 2)] + rng.uniform(-6, 6, 2))
    lo = np.min([a.min(0) for a in q], 0) - 4; q = [a - lo for a in q]; wh = np.max([a.max(0) for a in q], 0) + 4
    im = np.full((int(wh[1] * PPM), int(wh[0] * PPM)), 255, np.uint8); lab = rng.permutation(K); V, gt, path = [None] * K, {}, [None] * K
    for (d, v, a), z, j in zip(chosen, q, lab):
        cv2.polylines(im, [np.round(ink(*z.T) * PPM * 16).astype(np.int32).reshape(-1, 1, 2)], False, 0, 4, cv2.LINE_AA, 4)
        V[j] = v[a:a + N][::2]; gt[f"R{j + 1:02d}"] = [round(float(t), 1) for t in z[a] * PPM]; path[j] = z
    gt = {k: gt[k] for k in sorted(gt)}; A = out / "environment/assets"; A.mkdir(parents=True, exist_ok=True); (out / "tests").mkdir(exist_ok=True)
    cv2.imwrite(str(A / "sheet.png"), im)
    with open(A / "speed.csv", "w") as f:
        f.write("time_s," + ",".join(gt) + "\n")
        for t in range(len(V[0])): f.write(f"{t * .01:.2f}," + ",".join(f"{v[t]:.2f}" for v in V) + "\n")
    (out / "tests/gt.json").write_text(json.dumps({"task_id": "comm-pen-speed-overlay-001", "tolerance_px": 60, "answers": gt}, indent=2))
    if "--check" in sys.argv: check(A / "speed.csv", path, gt)


DS = .25  # mm


def curvature(x, y, sm):
    s = np.r_[0, np.cumsum(np.hypot(np.diff(x), np.diff(y)))]; k, i = np.unique(s, return_index=True); u = np.arange(0, s[-1], DS)
    X, Y = G(np.interp(u, k, x[i]), sm), G(np.interp(u, k, y[i]), sm); g = lambda a: np.gradient(a, DS); dx, dy = g(X), g(Y)
    return np.abs(dx * g(dy) - dy * g(dx)) / (dx * dx + dy * dy + 1e-9) ** 1.5, np.c_[X, Y]


def profile(v, k, hp, sw):
    """Correlation of log speed with minus log curvature at every start along one path, slow tempo removed."""
    s = np.r_[0, np.cumsum((v[1:] + v[:-1]) / 2 * .01)]; m = int(s[-1] / DS)
    if m >= len(k) - 1: return np.array([-1.])
    f = lambda a: G(a, sw) - G(G(a, sw), hp)
    w = f(np.log(np.interp((np.arange(m) + .5) * DS, s, v) + 1)); w = (w - w.mean()) / w.std()
    W = np.lib.stride_tricks.sliding_window_view(-f(np.log(k + .02)), m)
    return ((W - W.mean(1, keepdims=True)) @ w) / (m * W.std(1))


def check(csvf, path, gt):
    V = np.array(list(csv.reader(open(csvf)))[1:], float)[:, 1:].T; g = np.array(list(gt.values())) / PPM
    for name, (sm, hp, sw) in {"hp20": (3, 20, 2), "hp40": (3, 40, 2), "fine hp20": (2, 20, 1), "fine hp40": (2, 40, 1), "coarse hp20": (4, 20, 3)}.items():
        C = [curvature(*p.T, sm) for p in path]; R = [[profile(v, c, hp, sw) for c, _ in C] for v in V]
        b = linear_sum_assignment(-np.array([[r.max() for r in q] for q in R]))[1]
        e = [float(np.hypot(*(C[b[i]][1][R[i][b[i]].argmax()] - g[i]))) for i in range(K)]
        print(f"{name:12s} within 5 mm {sum(x <= 5 for x in e)}/{K}  errors mm {[round(x, 1) for x in e]}")


if __name__ == "__main__":
    main()
