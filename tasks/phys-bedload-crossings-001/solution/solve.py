import csv, json, itertools, sys
from pathlib import Path
import numpy as np, cv2 as cv
from scipy.spatial.distance import cdist


def signals(folder):
    cap = cv.VideoCapture(str(folder / "reach.mp4"))
    frames = []
    while cap.grab():
        frames.append(cap.retrieve()[1][:, :, 1])
    with (folder / "gates.csv").open() as f:
        A = list(csv.reader(f))[1:]
    gates = {l: np.array(row, dtype=int).reshape(-1, 3) for l, *row in A}
    return np.array(frames), gates


def rim(frames):
    y, x = np.mgrid[-13:14, -13:14]
    r = np.hypot(x, y)
    k = (
        -np.exp(-0.5 * ((r - 9.55) / 1.0) ** 2)
        + 0.5 * np.exp(-0.5 * ((r - 12) / 1.0) ** 2)
        + 0.5 * np.exp(-0.5 * ((r - 7.1) / 1.0) ** 2)
    )
    k -= k.mean()
    return np.stack(
        [cv.filter2D(im, cv.CV_32F, np.float32(k / abs(k).sum() * 2)) for im in frames]
    )


def score(paths, radius=10):
    vals = []
    for a, b in itertools.combinations(sorted(paths.keys()), 2):
        d = np.linalg.norm(paths[a] - paths[b], axis=1)
        runs = np.flatnonzero(np.diff(np.r_[False, d <= radius, False])).reshape(-1, 2)
        if len(runs):
            n, l = max((int(v - u), int(u)) for u, v in runs)
            vals.append((n, a + b, l))
    return sorted(vals, reverse=True)


def graph(cells, distance=17):
    arcs = []
    for p, q in zip(cells, cells[1:]):
        ex = q[None, :, 0] - p[:, None, 0]
        ey = q[None, :, 1] - p[:, None, 1]
        i, j = np.where((ex >= -distance) & (ex <= 5) & (np.abs(ey) <= 8))
        arcs.append((i, j, ex[i, j], ey[i, j]))
    layers = []
    for m, (a, b, x, y) in enumerate(arcs):
        if m == 0:
            continue
        r, t, u, v = arcs[m - 1]
        # Each incoming arc can continue along any outgoing arc at the same peak.
        start = np.searchsorted(a, t)
        size = np.searchsorted(a, t, side="right") - start
        p = np.repeat(np.arange(len(t)), size)
        q = np.arange(len(p)) + np.repeat(start - np.cumsum(size) + size, size)
        cost = np.hypot(1.35 * (x[q] - u[p]), y[q] - v[p])
        layers.append((p, q, cost))
    return arcs, layers


def paths_dag(cells, gates, alpha=1.0, eta=0.15, tau=0, steps=1, reverse=False, **kw):
    arcs, layers = graph(cells, **kw)

    ids = sorted(gates)
    costs = [alpha * np.clip((40 - g[:, 2]) / 10, 0, 3) ** 1.25 for g in cells]
    out = {}

    def prior(i, x, y):
        return 8 * np.hypot(cells[i][:, 0] - x, cells[i][:, 1] - y)

    for l in (ids[::-1] if reverse else ids) * steps:
        other = [out[z] for z in out if z != l]
        if other and tau:
            curves = np.stack(other, axis=1)
            cost = [
                val
                + tau * np.nan_to_num(np.exp(-(cdist(z[:, :2], f) ** 2) / 14)).max(1)
                for z, f, val in zip(cells, curves, costs)
            ]
        else:
            cost = costs
        (k, x, y), (h, u, v) = gates[l][[0, -1]]
        cost = list(cost)
        for mid, xx, yy in gates[l][1:-1]:
            cost[mid] = cost[mid] + prior(mid, xx, yy)
        pos, ind, dx, dy = arcs[k]
        d = prior(k, x, y)[pos] + cost[k + 1][ind]
        links = []
        for m in range(k + 1, h):
            p, q, c = layers[m - 1]
            _, j, s, s2 = arcs[m]
            edge = d[p] + c
            r = np.full(len(j), 1.0e12)
            np.minimum.at(r, q, edge)
            parent = np.zeros(len(j), int)
            ok = edge == r[q]
            parent[q[ok]] = p[ok]
            d = (
                r
                + cost[m + 1][j]
                + eta
                * (
                    np.maximum(0, s)
                    + np.maximum(0, -s - 13)
                    + np.maximum(0, np.abs(s2) - 3)
                )
            )
            links.append(parent)
        z = d + prior(h, u, v)[j]
        i = np.argmin(z)
        cur = np.full((len(cells), 2), np.nan)
        for m in reversed(range(k, h)):
            start, end = arcs[m][:2]
            cur[m + 1] = cells[m + 1][end[i], :2]
            if m > k:
                i = links[m - k - 1][i]
            else:
                cur[m] = cells[m][start[i], :2]
        out[l] = cur
    return out


def deblend(resp, coef=0.7):
    # estimate the matched response of an isolated rim relative to its local background
    grid = []
    for im in resp:
        y, x = np.where((im == cv.dilate(im, np.ones((13, 13), "uint8"))) & (im > 36))
        for i, j in zip(y, x):
            if j < 15 or j > 1003 or i < 48 or i > 83:
                continue
            grid.append(im[i - 12 : i + 13, j - 12 : j + 13] / im[i, j])
    filter_ = np.median(grid, axis=0)
    out = []
    for im in resp:
        a = im[46:88].copy()
        local = []
        for _ in range(6):
            y, x = np.where((a == cv.dilate(a, np.ones((9, 9), "uint8"))) & (a > 12))
            if not len(x):
                break
            h = a[y, x].copy()
            local.append(np.c_[x, y + 46, h])
            peak = np.zeros_like(a)
            peak[y, x] = h
            a -= coef * cv.filter2D(peak, -1, filter_[::-1, ::-1])
            a[y, x] = -1000
        v = np.concatenate(local)
        out.append(v[np.argsort(-v[:, 2])[:115]])
    return out


def solve(folder):
    frames, gates = signals(folder)
    candidates = deblend(rim(frames))
    paths = paths_dag(candidates, gates, alpha=0.45, tau=1.2, steps=2)
    count, pair, start = score(paths)[0]
    x = float(np.mean([paths[l][start : start + count, 0] for l in pair]))
    return {"pair": pair, "x": x}


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    (folder / "answer.json").write_text(json.dumps(solve(folder)) + "\n")
