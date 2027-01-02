"""Design and score an independent schedule using motion capture and timestamps only."""
from pathlib import Path
import json, itertools as it
import numpy as np
from scipy.spatial.transform import Rotation, Slerp
from scipy.stats import qmc
from collections import Counter

surveys = [15, 59, 111, 142, 178, 235, 303, 393, 433, 474, 572, 627]


def poses(g, t):
    return (
        Slerp(g[:, 0], Rotation.from_quat(g[:, 4:]))(t).as_matrix(),
        np.array([np.interp(t, g[:, 0], x) for x in g[:, 1:4].T]).T,
    )


def replay(links, skip=()):
    s = [1 << i for i in range(44)]
    for k, (i, j) in enumerate(links, 1):
        if k not in skip:
            s[i] = s[j] = s[i] | s[j]
    return s


def grade(links):
    full = replay(links)
    f = Counter(links)
    safe = [
        j for j, e in enumerate(links, 1) if f[e] > 1 and replay(links, (j,)) == full
    ]
    scores = []
    for i, j in it.combinations(safe, 2):
        if set(links[i - 1]) & set(links[j - 1]):
            continue
        lost = sum((x ^ y).bit_count() for x, y in zip(full, replay(links, (i, j))))
        scores.append((lost, i, j))
    scores.sort(reverse=True)
    if len(scores) < 2:
        return None
    best, i, j = scores[0]
    if best < 8 or not 0 < scores[1][0] < best or j - i < 20:
        return None
    miss = [
        [u, v]
        for u, (a, b) in enumerate(zip(full, replay(links, (i, j))))
        for v in range(44)
        if ((a ^ b) >> v) & 1
    ]
    return dict(counts=list(map(int.bit_count, full)), pair=[i, j], missing=miss), [
        len(scores),
        sum(v[0] > 0 for v in scores),
        scores[:4],
    ]


def schedule(folder):
    g = np.loadtxt(folder / "mocap.txt")
    t = np.loadtxt(folder / "rgb.txt", usecols=0)
    frames = np.arange(10, 629)
    a = np.deg2rad(np.arange(0, 180, 15))
    xy = np.stack([0.47 * np.cos(a), 0.47 * np.sin(a)], 1)
    tips = np.concatenate(
        [np.stack([xy, -xy], 1), np.full((len(xy), 2, 1), 0.84)], 2
    ).round(8)
    R, C = poses(g, t[frames])
    w = (tips[None] @ R[:, None].transpose(0, 1, 3, 2)) + C[:, None, None]
    valid = (
        np.diff(g[:, 0])[np.searchsorted(g[:, 0], t[frames]) - 1] <= 0.025
    ) & ~np.isin(frames, surveys)
    for seed in range(3912027, 3913027):
        rng = np.random.default_rng(seed)
        h = qmc.Halton(3, seed=seed, scramble=True).random(44)
        xyz = (h * [2.9, 2.15, 1.06] + [-1.12, -0.34, 0.50]).round(4)
        dd = ((w[:, :, :, None, :] - xyz) ** 2).sum(-1)
        sel = dd.argmin(-1)
        sep = np.linalg.norm(xyz[sel][..., None, :] - xyz, axis=-1)
        margins = np.divide(
            dd - dd.min(-1, keepdims=True),
            2 * sep,
            out=np.full_like(dd, np.inf),
            where=sep > 0,
        ).min((-1, -2))
        allowed = (margins >= 0.060) & valid[:, None] & (sel[:, :, 0] != sel[:, :, 1])
        idx = np.where(allowed.any(1))[0]
        if len(idx) < 104:
            continue
        bins = [
            np.argwhere(allowed & np.isin(np.arange(len(frames)), v)[:, None])
            for v in np.array_split(np.arange(len(frames)), 104)
        ]
        other = {}
        for d in [-0.02, -0.01, 0.01, 0.02]:
            rot, cent = poses(g, t[frames] + d)
            other[d] = (
                tips[None] @ rot[:, None].transpose(0, 1, 3, 2) + cent[:, None, None, :]
            )
        for trial in range(1000):
            chosen = {
                int(i): int(j)
                for v in bins
                if len(v)
                for i, j in [v[rng.integers(len(v))]]
            }
            for i in rng.choice(
                np.setdiff1d(idx, list(chosen)), 104 - len(chosen), replace=False
            ):
                chosen[int(i)] = int(rng.choice(np.where(allowed[i])[0]))
            u, v = np.array(sorted(chosen.items())).T
            edges = np.sort(sel[u, v], 1)
            if len(np.unique(edges)) < 22:
                continue
            if not all(
                np.array_equal(
                    ((x[u, v, :, None, :] - xyz) ** 2).sum(-1).argmin(-1), sel[u, v]
                )
                for x in other.values()
            ):
                continue
            result = grade([tuple(e) for e in edges.tolist()])
            if result:
                print(
                    seed,
                    trial,
                    "min margin",
                    margins[u, v].min(),
                    "nodes",
                    len(np.unique(edges)),
                    "eligible,positive,best",
                    result[1],
                    flush=True,
                )
                p = [
                    dict(frame=int(frames[i]), tips=tips[j].tolist())
                    for i, j in zip(u, v)
                ]
                return (
                    dict(
                        seed=seed,
                        draw=trial,
                        caches=xyz.tolist(),
                        survey=surveys,
                        pulses=p,
                    ),
                    result[0],
                    sel[u, v],
                )
        print("checked seed", seed, flush=True)
    raise RuntimeError


if __name__ == "__main__":
    folder = Path(__file__).resolve().parent
    s, gt, links = schedule(folder)
    assert s == json.loads((folder / "schedule.json").read_text())
    assert gt == json.loads((folder.parent / "tests/gt.json").read_text())
    print("Verified first qualifying draw and reference.")
