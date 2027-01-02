"""Area sampling of a translated square-cell mask and counting detector."""

import numpy as np


def offsets(gen):
    """Independent stage errors per repeat, in right/down pixel units."""
    return gen.uniform(-0.20, 0.20, (16, 2))


def transmit(gates, offset):
    """Integrate the open area using separable overlaps on a periodic grid."""
    result = gates.astype(float)
    for v, axis in zip(offset.T, (-1, -2), strict=True):
        pos = np.maximum(v, 0)[:, None, None]
        neg = np.maximum(-v, 0)[:, None, None]
        result = (
            (1 - pos - neg) * result
            + pos * np.roll(result, 1, axis)
            + neg * np.roll(result, -1, axis)
        )
    return result


def flat(transmissions):
    return np.rint(transmissions.sum(0) * 4095).astype(np.uint16)


def sensor(energy, transmissions, shot):
    # 64 independent counts with identical mean sum to one Poisson draw.
    # A single acquisition is one complete set of 16 repeats.
    expected = 2**24 * (energy * transmissions).sum(0) / 1.0e8
    counts = np.rint(shot.poisson(64 * expected) / 64)
    assert counts.min() >= 0 and counts.max() < 2**32
    return counts.astype(np.uint32)
