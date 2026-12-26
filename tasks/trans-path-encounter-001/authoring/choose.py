
import numpy as np
from design import search
from experiment import maskgen
from optimize import N, assemble, score

ITEMS = [
    (19349, 2451),
    (50361, 19798),
    (48568, 6780),
    (40211, 12756),
    (49953, 16860),
    (19348, 2366),
    (48887, 9183),
    (50943, 23449),
]


def ask(v, vis):
    x = np.where(vis[:, :, None], v, np.nan)
    D = np.linalg.norm(x[:, None, None, 0, :] - x[None, :, 1:, :], axis=-1)
    path = np.nanmin(D, (0, 1))
    sync = np.nanmin(D[np.arange(N), np.arange(N)], 0)
    miss = np.zeros(4)
    for k in range(4):
        obs = np.flatnonzero(vis[:, k])
        dt = np.diff(obs)
        miss[k] = max(
            np.linalg.norm(np.diff(v[obs, k], axis=0), axis=1)[dt > 1], default=0
        )
    k = path.argmin()
    M = D[:, :, k]
    i, j = np.unravel_index(np.nanargmin(M), M.shape)
    margin = [np.diff(np.sort(h)[:2])[0] for h in (path, sync, -miss)]
    margin.append(
        np.nanmin((M[np.triu_indices(N)] if i > j else M[np.tril_indices(N)])) - M[i, j]
    )
    return (
        [k + 1, sync.argmin() + 1, k + 1 if i > j else 0, miss.argmax()],
        np.array(margin),
        [i, j],
    )


def pick(v, num):
    fallback = []
    for s in range(num * 100, num * 100 + 65):
        vis = maskgen(s)
        if len(set(vis.sum(0))) == 1 or max(vis.sum(0)) >= 11:
            continue
        if min(vis.sum(0)) < 7 or min((vis[:, [0]] & vis[:, 1:]).sum(0)) < 4:
            continue
        l, m, ij = ask(v, vis)
        if m.min() < 11 or abs(ij[0] - ij[1]) < 3:
            continue
        obs = [x[z] for x, z in zip(v, vis)]
        E = score(np.where(vis[:, :, None], v, np.nan))
        greedy = assemble(obs, 1e9, True)
        fail = greedy is None or greedy[0] > E * 1.2
        fallback.append((fail, m.min(), s))
        if len(fallback) >= 3 and fail:
            break
    for fail, _, s in sorted(fallback, reverse=True):
        vis = maskgen(s)
        obs = [x[z] for x, z in zip(v, vis)]
        E = score(np.where(vis[:, :, None], v, np.nan))
        stats = {}
        ans = assemble(obs, E * 1.4, stats=stats)
        if len(stats["best"]) == 1 and abs(E - ans[0]) < 0.01:
            return s, fail, round(E), stats["nodes"], ask(v, vis)[1].round(1).tolist()


if __name__ == "__main__":
    data = search()
    for i, kt in enumerate(ITEMS, 1):
        _, info, v, u = next(x for x in data if x[1][:2] == kt)
        print(i, kt, pick(v[::4], i), flush=True)
