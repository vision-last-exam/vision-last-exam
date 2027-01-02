import numpy as np
from scipy.spatial.distance import cdist


def pathcost(s, lo, hi, identity, scale=1):
    # For each centre, find the cheapest full route through the given point, ignoring labels on interior frames.
    # The cost is squared discrete acceleration summed over both coordinates.
    ids = [
        np.flatnonzero(np.isfinite(f[:, 0]))
        if lo < i < hi
        else np.array([identity[0 if i == lo else 1]])
        for i, f in enumerate(s)
    ]
    edge = {}
    forward = {}
    via = {}
    for i in range(lo + 1, hi + 1):
        a, b = ids[i - 1 : i + 1]
        j, k = np.where(cdist(s[i - 1, a], s[i, b]) <= 16)
        edge[i] = u, w = (a[j], b[k])
        if i == lo + 1:
            forward[i] = np.zeros(len(j))
            continue
        p, q = edge[i - 1]
        j, k = np.where(q[:, None] == u[None, :])
        err = np.linalg.norm(s[i - 2, p[j]] - 2 * s[i - 1, q[j]] + s[i, w[k]], axis=1)
        cost = (
            err**2 if scale is None else 2 * scale**2 * (np.hypot(1, err / scale) - 1)
        )
        via[i] = (j, k, cost)
        z = np.full(len(u), np.inf)
        np.minimum.at(z, k, forward[i - 1][j] + cost)
        forward[i] = z
    back = np.zeros(len(edge[hi][0]))
    out = {}
    opt = forward[hi].min()
    for i in range(hi, lo, -1):
        z = np.full(s.shape[1], np.inf)
        np.minimum.at(z, edge[i][1], back + forward[i])
        out[i] = z - opt
        if i == lo + 1:
            break
        j, k, cost = via[i]
        new = np.full(len(edge[i - 1][0]), np.inf)
        np.minimum.at(new, j, back[k] + cost)
        back = new
    return out


def check(src, folder):
    import csv
    from itertools import combinations

    from scipy.io import loadmat

    obs = loadmat(src, squeeze_me=True)["trackData"][:341]
    rows = [{int(x[3]): x[:2] - 1 for x in f if np.isfinite(x[3])} for f in obs]
    s = np.full((len(rows), 1 + max(max(q) for q in rows), 2), np.nan)
    for i, pts in enumerate(rows):
        for j, y in pts.items():
            s[i, j] = y
    with (folder / "environment/assets/gates.csv").open() as f:
        gates = {
            l: np.array(list(map(int, row))).reshape(-1, 3)[[0, -1]]
            for l, *row in list(csv.reader(f))[1:]
        }
    # Permute every cloud independently. Pick the nearest centre at each endpoint.
    rng = np.random.default_rng(24586)
    for f in s:
        rng.shuffle(f)
    lut = {}
    for l, G in gates.items():
        lut[l] = [
            int(np.nanargmin(np.linalg.norm(s[i] - [x, y], axis=1))) for i, x, y in G
        ]
    out = {}
    for scale in [None, 1.0, 0.5]:
        P = {l: pathcost(s, *gates[l][:, 0], lut[l], scale) for l in gates}
        tracks = {l: np.full((len(s), 2), np.nan) for l in P}
        for l, pp in P.items():
            for i, p in pp.items():
                tracks[l][i] = s[i, p.argmin()]
        ranking = []
        for a, b in combinations(tracks, 2):
            near = np.linalg.norm(tracks[a] - tracks[b], axis=1) <= 10
            for l, h in np.flatnonzero(np.diff(np.r_[False, near, False])).reshape(
                -1, 2
            ):
                ranking.append(
                    (
                        int(h - l),
                        a + b,
                        int(l),
                        round(
                            float(np.mean([tracks[a][l:h, 0], tracks[b][l:h, 0]])), 4
                        ),
                    )
                )
        results = {"longest": sorted(ranking, reverse=True)[:5]}
        for lo, hi, primary in [(151, 195, True), (209, 251, False)]:
            excess = []
            for i in range(lo, hi):
                d = cdist(s[i], s[i])
                opposite = d > 10 if primary else d <= 10
                all_costs = P["C"][i][:, None] + P["E"][i][None, :]
                np.fill_diagonal(all_costs, np.inf)
                excess.append(all_costs[opposite].min() - all_costs.min())
            results[str(lo)] = dict(
                min_extra_cost=float(min(excess)),
                frames_with_strict_preference=sum(int(x > 1.0e-7) for x in excess),
                frames=hi - lo,
            )
        out["quadratic" if scale is None else "pseudo_Huber_" + str(scale)] = results
    return out


if __name__ == "__main__":
    import json
    import sys
    from pathlib import Path

    print(json.dumps(check(sys.argv[1], Path(__file__).resolve().parents[1]), indent=2))
