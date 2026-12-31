"""Render the asynchronous receiver array from real mono source excerpts."""

import numpy as np
from scipy import signal

MARKS = [
    0,
    1,
    3,
    4,
    6,
    8,
    9,
    10,
    13,
    15,
    16,
    18,
    19,
    20,
    22,
    23,
    24,
    26,
    27,
    30,
    32,
    33,
    35,
    36,
    37,
    39,
    41,
    42,
]
DELAYS = [-28, -23, -17, -13, -9, -3, 1, 6, 12, 16, 22, 27]
N = 69120
GUARD = 2304


def balanced(extended):
    """Zero-phase two-band crossover and source gains, before propagation."""
    x = np.asarray(extended, dtype=float)
    assert x.shape == (12, N + 2 * GUARD)
    bands = []
    for lo, hi in [(160, 1900), (2400, 12500)]:
        b = signal.butter(6, [lo, hi], btype="bandpass", fs=48000, output="sos")
        y = signal.sosfiltfilt(b, x, axis=-1)
        bands.append(y / np.sqrt(np.mean(y * y, axis=1, keepdims=True)))
    y = sum(bands)
    return y / np.sqrt(np.mean(y * y, axis=1, keepdims=True))


def encode(extended):
    x = balanced(extended)
    rng = np.random.default_rng(0x17AC012BD7A879E6A97EA434BE9D488B)
    marks = rng.permutation(MARKS)
    offsets = rng.integers(-1200, 1201, 28)
    offsets[marks == 0] = 0
    pol = rng.choice([-1, 1], 28)
    pol[marks == 0] = 1
    delays = np.array(DELAYS)
    travel = offsets[:, None] + (marks[:, None] - 21) * delays[None, :]
    y = np.zeros((N, 28))
    for i, row in enumerate(travel):
        for a, tau in zip(x, row):
            start = GUARD - tau
            y[:, i] += a[start : start + N]
    drift = rng.integers(-3, 4, 28) * 3
    drift[marks == 0] = 0
    drift[marks == 42] = 9
    y = warp(y, drift)
    gain = pol * np.sqrt(np.mean(y * y, axis=0))
    y /= gain
    scale = 0.96 / np.max(abs(y))
    ctrl = dict(
        drift=drift.tolist(),
        polarity=pol.tolist(),
        marks=marks.tolist(),
        offsets=offsets.tolist(),
        delays=delays.tolist(),
        gains=(scale / gain).tolist(),
    )
    return y * scale, ctrl


def warp(data, drift, inverse=False):
    from scipy.ndimage import map_coordinates

    n = len(data)
    axis = np.arange(n) - n // 2
    factor = 1.0 + drift / (n // 2)
    if inverse:
        factor = 1 / factor
    return np.stack(
        [
            map_coordinates(x, [(axis * f + n // 2)], order=5, mode="reflect")
            for x, f in zip(data.T, factor)
        ],
        axis=1,
    )
