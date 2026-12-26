"""Global order, registration and tracking, with a proof by nonnegative prefix bound."""

from itertools import permutations

import numpy as np

N = 11
W = 16


def views(uv):
    x, y = uv.T
    return np.stack((uv, np.column_stack((-y, x)), -uv, np.column_stack((y, -x))))


ORD = {m: list(permutations(range(4), m)) for m in (2, 3, 4)}


def bank(uv):
    k = len(uv)
    ar = np.zeros((4, len(ORD[k]), 4, 2))
    seen = np.zeros((len(ORD[k]), 4), bool)
    for i, ids in enumerate(ORD[k]):
        ar[:, i, list(ids)] = views(uv)
        seen[i, list(ids)] = True
    return ar.reshape(-1, 4, 2), np.tile(seen, (4, 1))


def score(X):
    E = 0
    for a in range(4):
        t = np.flatnonzero(np.isfinite(X[:, a, 0]))
        dt = np.diff(t)
        vel = np.diff(X[t, a], axis=0) / dt[:, None]
        E += ((vel**2) * dt[:, None]).sum() + W * (np.diff(vel, axis=0) ** 2).sum()
    return E


def assemble(obs, ceiling, greedy=False, stats=None, limit=20000):
    pos, vis = map(np.vstack, zip(*(bank(u) for u in obs[1:])))
    ix = np.repeat(np.arange(1, N), [4 * len(ORD[len(x)]) for x in obs[1:]])
    bits = 1 << (ix - 1)
    flag = vis.astype("int32") @ np.array([1, 2, 4, 8])
    choices = {}

    def pool(mask, prev):
        if (mask, prev) not in choices:
            keep = (mask & bits) != 0
            if mask & (mask - 1) == 0:
                keep &= flag == 15
            keep &= (flag | prev) == 15
            choices[mask, prev] = np.flatnonzero(keep)
        return choices[mask, prev]

    bound = ceiling
    paths = []
    nodes = 0

    def recurse(mask, cost, path, last, vel, prev, history):
        nonlocal bound, paths, nodes
        nodes += 1
        if nodes > limit:
            raise OverflowError(nodes)
        if not mask:
            paths.append((cost, tuple(path)))
            if counts > 0 and len(paths) >= counts:
                bound = sorted(paths)[counts - 1][0]
            return
        rows = pool(mask, prev)
        if not len(rows):
            return
        dt = 2 - history.astype("int32")
        speed = (pos[rows] - last) / dt[:, None]
        val = (speed**2) * dt[:, None]
        if path:
            val += W * np.nan_to_num((speed - vel) ** 2)
        inc = ((val.sum(axis=2)) * vis[rows]).sum(axis=1)
        legal = np.flatnonzero(inc <= bound - cost + 1e-6)
        if not len(legal):
            return
        ii = legal[inc[legal].argsort()]
        for j in ii[:1] if greedy else ii:
            if cost + inc[j] > bound + 1e-6:
                break
            r = rows[j]
            use = vis[r, :, None]
            recurse(
                mask ^ int(bits[r]),
                cost + inc[j],
                path + [r],
                np.where(use, pos[r], last),
                np.where(use, speed[j], vel),
                int(flag[r]),
                vis[r],
            )

    counts = 1 if stats is None else 2
    recurse(
        (1 << (N - 1)) - 1,
        0,
        [],
        obs[0],
        np.full((4, 2), np.nan),
        15,
        np.ones(4, dtype=bool),
    )
    if stats is not None:
        stats.update(
            nodes=nodes, found=len(paths), best=[round(v) for v, _ in sorted(paths)[:2]]
        )
    if not paths:
        return None
    E, keys = min(paths)
    ids = list(keys)
    return (
        E,
        [0] + ix[ids].tolist(),
        np.stack([obs[0], *np.where(vis[ids, :, None], pos[ids], np.nan)]),
    )
