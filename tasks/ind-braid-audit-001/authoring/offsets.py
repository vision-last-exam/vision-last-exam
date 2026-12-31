"""Necessary feasibility tests on short runs of exactly observed mixed drives."""

from itertools import product

import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import maximum_flow


def debox(y):
    b = np.zeros(32)
    b[np.arange(-2, 3)] = 1
    raw = np.rint(np.fft.ifft(np.fft.fft(y) / np.fft.fft(b)).real).astype(int)
    assert np.array_equal(y, sum(np.roll(raw, j, axis=1) for j in range(-2, 3)))
    assert np.all((raw % 2 == 0) & (abs(raw) <= 4))
    return raw // 2 + 2


def compatible(a, b):
    """Can the signs shared between two rows satisfy both sets of counts?"""
    z = np.zeros((68, 68), np.int32)
    j = np.arange(32)
    for h in (1, 3, 5):
        z[j, 32 + (j + h) % 32] = 1
    # One independent value on each side goes to a dummy node.
    z[:32, 65] = 1
    z[64, 32:64] = 1
    z[66, :32] = a
    z[32:64, 67] = b
    z[66, 64] = sum(b)
    z[65, 67] = sum(a)
    z[64, 65] = 128
    return maximum_flow(csr_matrix(z), 66, 67).flow_value == sum(a) + sum(b)


def survives(d, k, steps):
    """Force remaining binary variables whenever a count bound is tight."""
    w = len(steps) + 1
    vals = np.stack(
        [np.roll(d[(k + r) % 172], s) for r, s in enumerate(np.cumsum((0, *steps)))]
    )
    lower = np.zeros((w + 3, 32), int)
    upper = np.ones_like(lower)
    for _ in range(16):
        low, high = [
            sum(np.roll(base[3 - h : 3 - h + w], h * h, axis=1) for h in range(4))
            for base in (lower, upper)
        ]
        if np.any(low > vals) or np.any(high < vals):
            return False
        before = (upper - lower).sum()
        for h in range(4):
            i = slice(3 - h, 3 - h + w)
            newlo = np.maximum(
                lower[i], upper[i] + np.roll(vals - high, -h * h, axis=1)
            )
            newhi = np.minimum(upper[i], lower[i] + np.roll(vals - low, -h * h, axis=1))
            if np.any(newlo > newhi):
                return False
            lower[i], upper[i] = newlo, newhi
        if (upper - lower).sum() == before:
            break
    return True


def exclude(x):
    d = debox(x)
    valid = [
        {j for j in range(32) if compatible(d[k], np.roll(d[(k + 1) % 172], j))}
        for k in range(172)
    ]
    print("adjacent-row candidates", sum(map(len, valid)))
    for r in (2, 3, 4, 5, 6):
        while True:
            before = sum(map(len, valid))
            for k in range(172):
                ids = [(k + j) % 172 for j in range(r)]
                if all(len(valid[i]) == 1 for i in ids) and r != 2:
                    continue
                keep = [set() for i in ids]
                for steps in product(*(valid[i] for i in ids)):
                    if survives(d, k, steps):
                        for j, z in enumerate(steps):
                            keep[j].add(z)
                if not keep[0]:
                    print("no admissible sequence", k, r + 1)
                    return None
                for j, i in enumerate(ids):
                    valid[i] = keep[j]
            if before == sum(map(len, valid)):
                break
        print("width", r + 1, "remaining", sum(map(len, valid)))
        if sum(map(len, valid)) == 172:
            break
    assert all(len(v) == 1 for v in valid)
    steps = [next(iter(v)) for v in valid]
    assert sum(steps) % 32 == 0
    return np.cumsum([0, *steps[:-1]]) % 32


if __name__ == "__main__":
    from generate import controls

    t, p = controls()
    s = t[:, np.array(p["ring"]) - 1]
    assert np.array_equal(exclude(s), p["indexing"])
    assert exclude(s[:, ::-1]) is None
