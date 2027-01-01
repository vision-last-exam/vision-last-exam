"""Track a mass distribution through time using annular support and a capacitated flow of velocity states."""

import os

for key in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[key] = "1"
from pathlib import Path
import sys, csv, json
import cv2
from PIL import Image
import numpy as np
from scipy.ndimage import gaussian_filter, maximum_filter
import scipy.sparse as sp
from scipy.optimize import linprog

cv2.setNumThreads(1)


def observations(root):
    def read(key):
        rows = list(csv.reader((root / (key + ".csv")).read_text().splitlines()))
        return np.array(rows[1:], int)

    arr = [
        np.array(Image.open(root / f"strip_{i:03d}.webp").convert("L")).reshape(
            25, 72, 1019
        )
        for i in range(0, 325, 25)
    ]
    return np.concatenate(arr), read("in"), read("out")


def rim(im, r=10):
    y, x = np.mgrid[-14:15, -14:15]
    ro = np.hypot(x, y)
    p = np.exp(-0.5 * ((ro - r) / 1.1) ** 2)
    q = np.exp(-0.5 * ((abs(ro - r) - 3) / 1.7) ** 2)
    return cv2.filter2D(im, cv2.CV_32F, (q / q.sum() - p / p.sum()).astype(np.float32))


def candidates(frames, q=7, r=9, radius=10):
    loc = np.stack([np.clip(rim(im, radius)[12:62], 0, 80) for im in frames])

    z = gaussian_filter(loc, (0, 0.7, 0.7))
    # one detection can be a superposition of several beads.
    peaks = (maximum_filter(z, (1, r, r)) == z) & (z > q)
    t, y, x = np.nonzero(peaks)
    ok = (x >= 83) & (x <= 935) & (y > 2) & (y < 45)
    det = np.array([x + 1, y + 41, z[t, y, x]]).T
    return [det[ok & (t == i)] for i in range(len(z))]


def build(det, entrance, exit, scale=1):
    # Node types: +1 entry, -1 exit, 0 observed. Internal graph preserves all gates.
    nodes = []
    start = []
    for t, items in enumerate(det):
        current = []
        for x, y, s in items:
            if 85 <= x <= 930:
                current.append(len(nodes))
                nodes.append([t, x, y, s, 0])
        for tags, side in [(entrance, 1), (exit, -1)]:
            for k, x, y in tags:
                if k == t:
                    current.append(len(nodes))
                    nodes.append([t, x, y, 30, side])
        start.append(current)
    nodes = np.asarray(nodes)
    incoming = [[] for _ in nodes]
    outgoing = [[] for _ in nodes]
    edges = []
    for m, (a, b) in enumerate(zip(start, start[1:])):
        a = np.array([u for u in a if nodes[u, 4] >= 0], int)
        b = np.array([v for v in b if nodes[v, 4] <= 0], int)
        h = nodes[b, None, 1:3] - nodes[a, 1:3]
        ii, jj = np.where(
            (h[:, :, 0] >= -20 * scale)
            & (h[:, :, 0] <= 6 * scale)
            & (abs(h[:, :, 1]) <= 10 * scale)
        )
        for i, j in zip(ii, jj):
            u = a[j]
            v = b[i]
            outgoing[u].append(len(edges))
            incoming[v].append(len(edges))
            edges.append((u, v, *h[i, j]))
    edges = np.array(edges)
    H = []
    rhs = np.zeros(len(edges) + len(nodes))
    for i, row in enumerate(nodes):
        prev = incoming[i]
        nxt = outgoing[i]
        kind = row[-1]
        if kind == 1:
            assert nxt, (row, "no exit")
            rhs[len(edges) + i] = 1
            for out in nxt:
                H.append((-i - 1, out, i))
        elif kind == -1:
            assert prev, (row, "no entry")
            rhs[len(edges) + i] = -1
            for inc in prev:
                H.append((inc, -i - 1, i))
        else:
            for inc in prev:
                for out in nxt:
                    H.append((inc, out, i))
    H = np.array(H)
    entries, exits, location = H.T
    op = sp.coo_matrix(
        (
            np.tile([1.0, -1.0], len(H)),
            (
                np.where(
                    H[:, :2].ravel() < 0,
                    len(edges) - 1 - H[:, :2].ravel(),
                    H[:, :2].ravel(),
                ),
                np.repeat(np.arange(len(H)), 2),
            ),
        ),
        shape=(len(rhs), len(H)),
    ).tocsc()
    capacity = sp.coo_matrix(
        (np.ones(len(H)), (location, np.arange(len(H)))), shape=(len(nodes), len(H))
    ).tocsc()
    inc = edges[entries, 2:4]
    out = edges[exits, 2:4]
    du = out - inc
    norm = np.hypot(du[:, 0], du[:, 1] * 0.62)
    norm[(entries < 0) | (exits < 0)] = 0
    speed = np.where((entries < 0)[:, None], out, inc)
    obs = nodes[location][..., 3]
    return {
        "norm": norm,
        "obs": obs,
        "speed": speed,
        "op": op,
        "capacity": capacity,
        "nodes": nodes,
        "location": location,
        "rhs": rhs,
    }


def fit(z, k=1.0, double=2.0, cost=1.0, integral=False):
    n = z["norm"]
    vel = z["speed"]
    obs = z["obs"]
    acc = np.log1p((n / 2) ** 2)
    quality = np.logaddexp(0, (17 - obs) * 0.3)
    c = (
        acc * k
        + quality * cost
        + np.maximum(vel[:, 0], 0) ** 2 * 0.06
        + vel[:, 1] ** 2 * 0.026
    )
    op = z["op"]
    cap = z["capacity"]
    q = len(z["nodes"])
    L = sp.hstack([cap, -sp.eye(q)], format="csc")
    M = sp.hstack([op, sp.csc_matrix((op.shape[0], q))], format="csc")
    print("program", op.shape, L.shape, flush=True)
    ans = linprog(
        np.r_[c, np.full(q, double)],
        A_ub=L,
        b_ub=np.ones(q),
        A_eq=M,
        b_eq=z["rhs"],
        bounds=(0, 1),
        integrality=1 if integral else None,
    )
    print(ans.message, flush=True)
    if not ans.success:
        return
    print(
        "fractional",
        np.count_nonzero(abs(ans.x - np.round(ans.x)) > 1e-4),
        "cost",
        ans.fun,
        "shared",
        ans.x[-q:].sum(),
        flush=True,
    )
    if not integral and np.any(abs(ans.x - np.round(ans.x)) > 1e-4):
        return fit(z, k, double, cost, True)
    return z["nodes"][z["location"][ans.x[:-q] > 0.5]]


def snapshots(points):
    return [
        sorted(int(row[1]) for row in points if row[0] == t and row[4] != -1)
        for t in range(13, 313, 13)
    ]


def reconstruct(root):
    x, entries, exits = observations(root)
    det = candidates(x)
    graph = build(det, entries, exits, 1.25)
    m = fit(graph)
    if m is None or len(m) != sum(exits[:, 0] - entries[:, 0]) + len(entries):
        m = fit(graph, integral=True)
    return {"positions": snapshots(m)}


if __name__ == "__main__":
    root = Path(sys.argv[1])
    out = json.dumps(reconstruct(root))
    print(out)
    if "--write" in sys.argv:
        (root / "answer.json").write_text(out + "\n")
