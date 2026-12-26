import numpy as np
from design import search
from optimize import N, assemble, score


def maskgen(seed):
    rng = np.random.default_rng(seed)
    vis = np.ones((N, 4), bool)
    for i in range(1, N - 1):
        k = rng.choice([0, 1, 2], p=[0.22, 0.48, 0.30])
        vis[i, rng.choice(np.flatnonzero(vis[i - 1]), k, replace=False)] = False
    return vis


if __name__ == "__main__":
    seen = set()
    for q, (k, t, ids, l, m, ij, a, d), v, u in search():
        if k in seen:
            continue
        seen.add(k)
        vis = maskgen(k)
        X = v[::4]
        obs = [a[b] for a, b in zip(X, vis)]
        E = score(np.where(vis[:, :, None], X, np.nan))
        stats = {}
        try:
            ans = assemble(obs, E * 1.4, stats=stats)
            greedy = assemble(obs, 1e9, True)
            print(
                k,
                t,
                round(E),
                stats,
                "true",
                ans[1] == list(range(N)) and abs(E - ans[0]) < 0.01,
                "greedy",
                None if greedy is None else round(greedy[0] / E, 1),
                flush=True,
            )
        except Exception as e:
            print(k, str(e), flush=True)
