"""Controls that only read the released sparse poses and timestamps."""

from itertools import pairwise

import numpy as np


def xyz(q):
    a, b, c = q.reshape(-1, 2, 3).transpose(2, 0, 1)
    r = 20 - 264 * np.cos(b) + 245 * np.cos(b - c) + 60 * np.sin(b - c)
    z = 113.5 + 264 * np.sin(b) + 60 * np.cos(b - c) - 245 * np.sin(b - c)
    return np.stack([r * np.cos(a), r * np.sin(a), z], axis=-1).reshape(-1, 6)


def guesses(records):
    """Fixed poses and phase-matched replays. The scored takes have no labels."""
    samples = np.array(records["calibration"])
    times = samples[:, 0]
    points = xyz(samples[:, 1:] * 1e-6)
    cuts = records["starts"]
    assert np.all(times < cuts[10])
    sizes = np.diff(cuts[10:]) // 10
    grid = np.concatenate(
        [
            (np.arange(n) * 10 + 4.5) / (r - l)
            for (l, r), n in zip(pairwise(cuts[10:]), sizes, strict=True)
        ]
    )

    def answer(w):
        assert w.shape == (sum(sizes), 6)
        return {"path": np.rint(w).astype(int).tolist()}

    for label, fixed in [
        ("zero", np.zeros(6)),
        ("first", points[0]),
        ("last", points[-1]),
        ("mean", points.mean(0)),
        ("median", np.median(points, axis=0)),
    ]:
        yield label, answer(np.tile(fixed, (len(grid), 1)))
    replays = []
    for ix, (a, b) in enumerate(pairwise(cuts[:11]), start=1):
        z = (times >= a) & (times < b)
        phase = (times[z] - a) / (b - a)
        replay = np.stack([np.interp(grid, phase, y) for y in points[z].T], 1)
        replays.append(replay)
        yield "replay-%02d" % ix, answer(replay)
    yield "average-phase", answer(np.mean(replays, axis=0))
    yield "median-phase", answer(np.median(replays, axis=0))
