"""Negative controls. All baselines below even know the TRUE first and last IDs."""

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "solution"))
from collections import Counter
from functools import lru_cache

import solve as sp


def tsp(distance, first, last):
    @lru_cache(None)
    def dp(cur, unused):
        if not unused:
            return distance[cur, last], (last,)
        candidates = []
        for nxt in unused:
            sub, order = dp(nxt, tuple(x for x in unused if x != nxt))
            candidates.append((distance[cur, nxt] + sub, (nxt,) + order))
        return min(candidates)

    return [
        first,
        *dp(first, tuple(i for i in range(len(distance)) if i not in [first, last]))[1],
    ]


def nearest(distance, first, last):
    unused = set(range(len(distance))) - {first, last}
    path = [first]
    while unused:
        nxt = min(unused, key=lambda k: distance[path[-1], k])
        path.append(nxt)
        unused.remove(nxt)
    return path + [last]


def pair(A, B):
    # Bidirectional Chamfer, minimizing over all four relative square orientations.
    d = np.linalg.norm(A[None, :, None, :] - sp.views(B)[:, None, :, :], axis=-1)
    w = d.min(1).mean(1) + d.min(2).mean(1)
    v = np.linalg.norm(A.mean(0) - sp.views(B).mean(1), axis=1)
    return w.min(), v.min()


def endpoint_greedy(obs, end):
    H = np.full((11, 4, 2), np.nan)
    H[0] = obs[0]
    path = [0]
    available = set(range(1, 11)) - {end}
    for step in range(1, 11):
        best = None
        for i in available or {end}:
            candidates, visible = sp.bank(obs[i])
            feasible = np.flatnonzero((visible | np.isfinite(H[step - 1, :, 0])).all(1))
            for k in feasible:
                H[step] = np.where(visible[k, :, None], candidates[k], np.nan)
                loss = sp.score(H[: step + 1])
                if best is None or loss < best[0]:
                    best = (loss, i, H[step].copy())
        if not best:
            return []
        _, i, H[step] = best
        path.append(i)
        available.discard(i)
    return path


def run():
    base = Path(__file__).resolve().parent
    frames = sp.decode(base.parent / "environment/assets/traffic.mp4")
    key = json.loads((base.parent / "tests/gt.json").read_text())
    total = Counter()
    for n, (scene, ans) in enumerate(key.items()):
        obs = sp.normalize(frames[n * 11 : n * 11 + 11])
        order = [int(v) - 1 for v in ans[0].split("-")]
        dists = np.array([[pair(a, b) for a in obs] for b in obs])
        results = {}
        for i, name in enumerate(["Chamfer", "centroids"]):
            for algorithm in (nearest, tsp):
                results[name + "_" + algorithm.__name__] = (
                    algorithm(dists[:, :, i], 0, order[-1]) == order
                )
        results["greedy_joint_end_known"] = endpoint_greedy(obs, order[-1]) == order
        print(scene, [k for k in results if results[k]], flush=True)
        total.update(results)
    print("Correct chronologies out of eight, both endpoints supplied:", dict(total))


if __name__ == "__main__":
    run()
