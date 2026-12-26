import itertools

import numpy as np
from choose import ITEMS, N, maskgen, search

SEEDS = (108, 207, 301, 422, 504, 601, 709, 821)
PHI = np.pi * np.arange(24) / 12
SITES = 740 * np.column_stack([np.sin(PHI), -np.cos(PHI)])
CANDIDATES = np.array(
    [
        p
        for p in itertools.combinations(range(24), 3)
        if min(np.diff(np.r_[p, p[0] + 24])) >= 3
    ]
)


def pick_sites(x, rng):
    # x observed target centers, relative to the station map.
    rays = x[None] - SITES[:, None]
    bearing = np.arctan2(rays[:, :, 1], rays[:, :, 0])
    tilt = (bearing - PHI[:, None] - np.pi / 2 + np.pi) % (2 * np.pi) - np.pi
    distances = np.diff(np.sort(tilt, axis=1), axis=1).min(1)
    sep = distances[CANDIDATES].min(1) * 180 / np.pi
    near = np.flatnonzero(sep >= max(0.9, min(4.0, sep.max() * 0.67)))
    if not len(near):
        near = sep.argsort()[-25:]
    idx = rng.choice(near, min(len(near), 120), replace=False)
    good = CANDIDATES[idx]
    normals = np.stack([-np.sin(bearing), np.cos(bearing)], axis=-1)
    cond = np.linalg.eigvalsh(
        np.einsum("ntki,ntkj->nkij", normals[good], normals[good])
    )[:, :, 0].min(1)
    # For every mixed correspondence compute residual via scalar triple product.
    b = (normals * SITES[:, None]).sum(2)
    L = np.concatenate([normals, b[:, :, None]], axis=-1)
    p, q, r = np.moveaxis(L[good], 1, 0)
    mixed = np.einsum("buvi,bwi->buvw", np.cross(p[:, :, None], q[:, None, :]), r)
    mixed = np.abs(mixed)
    n = np.arange(len(x))
    mixed[:, n, n, n] = 1e9
    lower = mixed.min((1, 2, 3)) / np.sqrt(3)
    grade = np.minimum.reduce([sep[idx] / 1.5, cond / 0.4, lower / 7])
    i = grade.argmax()
    return rng.permutation(good[i]), [sep[idx][i], cond[i], lower[i]]


def rot(x, k):
    a = x.astype(float).copy()
    for _ in range(k):
        a = np.stack([-a[:, 1], a[:, 0]], axis=-1)
    return a


def views(v, vis, n):
    rng = np.random.default_rng(n + 7120)
    turns = rng.integers(0, 4, N)
    for t in [0, N - 1]:
        if np.diff(np.sort(rot(v[t], turns[t])[:, 0])).min() < 22:
            turns[t] = (turns[t] + 1) % 4
    local = [rot(x, i) for x, i in zip(v, turns)]
    q = [pick_sites(x[m], rng) for x, m in zip(local, vis)]
    return local, turns, np.array([a for a, b in q]), np.array([b for a, b in q])


if __name__ == "__main__":
    allopt = search()
    for i, kt in enumerate(ITEMS):
        v = next(h[2][::4] for h in allopt if h[1][:2] == kt)
        vis = maskgen(SEEDS[i])
        local, turns, sites, g = views(v, vis, i + 1)
        print(i + 1, turns, g.min(0).round(3), g.argmin(0), flush=True)
