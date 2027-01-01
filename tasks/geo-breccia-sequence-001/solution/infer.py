"""Localize the two intersections of a longitudinal saw plane on a cylinder."""

from pathlib import Path
import json
import sys

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, maximum_filter, uniform_filter1d
from scipy.fft import rfft, irfft, next_fast_len


def read(p):
    return np.asarray(Image.open(p).convert("L"), dtype=np.float32)


def local(a, rad):
    x = gaussian_filter(a, (rad, 1.0)) - gaussian_filter(a, (19.0, 1.0))
    return np.clip(x / (x.std(0) + 2), -2.7, 2.7)


def queries(a, rad, trim):
    x = local(a, rad)[trim:-trim]
    q = []
    for start in (8, 122):
        m = np.stack([x[:, j : j + 2].mean(1) for j in range(start, start + 14, 2)])
        m -= m.mean(1, keepdims=True)
        q.append(m / np.maximum(1e-6, np.linalg.norm(m, axis=1, keepdims=True)))
    return np.stack(q)


def profile(w, templates, rad, angles, vertical):
    # Compute all sliding, column-wise correlations using zero-padded FFTs.
    v = local(w, rad)
    h = templates.shape[-1]
    n = next_fast_len(len(v) + h - 1, real=True)

    def rolling(a):
        return uniform_filter1d(a, h, axis=0)[h // 2 : len(v) - h + h // 2 + 1]

    den = np.sqrt(np.maximum(1e-3, (rolling(v * v) - rolling(v) ** 2) * h))
    a = rfft(v, n, axis=0)
    curves = []
    for t in templates.reshape(-1, h):
        coeff = rfft(t[::-1], n)
        s = irfft(a * coeff[:, None], n, axis=0)[h - 1 : len(v)] / den
        curves.append(s)
    l, r = np.stack(curves).reshape(2, 7, -1, v.shape[1]).max(1)
    other = maximum_filter(
        np.roll(r, v.shape[1] // 2, axis=1),
        size=(2 * vertical + 1, 2 * angles + 1),
        mode=("nearest", "wrap"),
    )
    return np.array([l.max(1), r.max(1), (l + other).max(1), l.max(1) + r.max(1)])


def estimates(root, rad=1.5, trim=32, angles=10, vertical=3, compare=False):
    targets = [read(root / f"face_{i}.png") for i in range(1, 19)]
    bank = [queries(x, rad, trim) for a in targets for x in [a, a[::-1, ::-1]]]
    scores = []
    for path in sorted(root.glob("core_*.webp")):
        w = read(path)
        scores.append(np.array([profile(w, b, rad, angles, vertical) for b in bank]))
    T = np.stack(scores).transpose(1, 0, 2, 3).reshape(18, 2, 64, 4, -1)
    return T if compare else T[:, :, :, 2]


def gaps(root, trim=32):
    rows = []
    for p in sorted(root.glob("core_*.webp")):
        a = read(p)[:, 4:-4]
        # Overexposed wraparound labels and empty tray outside the specimen.
        skip = ((a < 20).mean(1) > 0.60) | ((a > 225).mean(1) > 0.60)
        count = np.convolve(skip, np.ones(352, dtype=int), mode="valid")
        rows.append(np.pad(count, (trim, trim), constant_values=352))
    return np.array(rows)


def solve(field, trim=32, gap=310, block=60, excluded=None):
    # Use one upper bound per depth bin, without requiring peaks at particular depths.
    import scipy.optimize as opt
    import scipy.sparse as sp

    m, _, n, z = field.shape
    p = np.arange(0, z, block)
    maxima = np.maximum.reduceat(field.max(1), p, axis=-1)
    idx, core, bin_id = np.where(maxima > 0)
    m0 = len(idx)
    weight = maxima[idx, core, bin_id]
    low = p[bin_id]
    high = np.minimum(low + block, z) - 1
    rows = []
    cols = []
    vals = []
    lb = []
    ub = []

    def add(ii, v, a, b):
        rows.extend([len(lb)] * len(ii))
        cols.extend(ii)
        vals.extend(v)
        lb.append(a)
        ub.append(b)

    for i in range(m):
        cols_i = np.flatnonzero(idx == i)
        add(cols_i, np.ones(len(cols_i)), 1, 1)
    for j in range(n):
        cols_j = np.flatnonzero(core == j)
        for y in np.unique(low[cols_j]):
            # Even the greatest separation within any two of these bins is too small.
            subset = cols_j[(low[cols_j] >= y) & (high[cols_j] < y + gap)]
            if len(subset) > 1:
                add(subset, np.ones(len(subset)), 0, 1)
        for k in [2, 4]:
            add(
                [*cols_j, m0 + j],
                [*np.ones(len(cols_j)), -k],
                0 if k == 2 else -2,
                2 if k == 2 else 0,
            )
    add(np.arange(m0, m0 + n), np.ones(n), 6, 6)
    if excluded:
        # Exclude this particular mapping to sections, irrespective of pose.
        pairs = {(i - 1, r[0] - 1) for r in excluded for i in r[1::2]}
        mask = [a for a, pair in enumerate(zip(idx, core)) if pair in pairs]
        add(mask, np.ones(len(mask)), 0, m - 1)
    H = sp.coo_matrix((vals, (rows, cols)), shape=(len(lb), m0 + n)).tocsc()
    r = opt.milp(
        np.r_[-weight.astype(float), np.zeros(n)],
        bounds=opt.Bounds(0, 1),
        integrality=1,
        constraints=opt.LinearConstraint(H, lb, ub),
        options={"mip_rel_gap": 0.0},
    )
    assert r.success
    pieces = {}
    for l in np.flatnonzero(r.x[:m0] > 0.5):
        f = field[idx[l], :, core[l], low[l] : high[l] + 1]
        u, b = np.unravel_index(f.argmax(), f.shape)
        pieces.setdefault(int(core[l]) + 1, []).append(
            (int(low[l] + b) + 176 - trim, int(idx[l]) + 1, int(u))
        )
    trays = []
    rows = []
    closest = 1000
    for core_id, triples in sorted(pieces.items()):
        triples.sort()
        trays.append([core_id, *[v for _, i, q in triples for v in (i, q)]])
        rows.append([t[0] for t in triples])
        closest = min(closest, min(np.diff(rows[-1])))
    return round(float(-r.fun), 7), trays, rows, int(closest)


def run(root):
    field = estimates(root)
    use = np.where((gaps(root) <= 35)[None, None], field, -10.0)
    got = solve(use, block=90)
    print("score, trays, estimated centers, min separation", got)
    result = json.dumps({"trays": got[1]})
    if "--write" in sys.argv:
        (root / "answer.json").write_text(result + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
