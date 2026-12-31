"""Recover the nonlinear screen before doing switching tomography."""

import numpy as np
from pairing import N


def incidence(channels, gates, offsets=None):
    # Keep one orientation from each opposite pair of lags.
    lags = [
        y * N + x for y in range(N) for x in range(N) if (y, x) < ((-y) % N, (-x) % N)
    ]
    numbers = {p: i for i, p in enumerate(lags)}
    rows = []
    base = 0
    for j, channel in enumerate(channels):
        u, v, q = np.array([t[:3] for t in channel]).T
        if offsets is None:
            loc = [0] * len(lags)
            tags = (np.array([u, v, u * v]).T % 2) @ [1, 2, 4]
            rays = [int(m) << base for m in tags]
            base += 3
            sub = [0] * len(u)
            scale = 1
        else:
            loc = [0] * (len(lags) * 4)
            rays = [0] + [1 << (base + k) for k in range(len(channel) - 1)]
            base += len(channel) - 1
            sub = ((q + offsets[j]) % 4).tolist()
            scale = 4
        for i, (x, y, _, _) in enumerate(channel):
            for k, (xx, yy, _, _) in enumerate(channel[:i]):
                p = (y - yy) % N * N + (x - xx) % N
                r = (yy - y) % N * N + (xx - x) % N
                key = min(p, r)
                if key in numbers:
                    v = (sub[i] - sub[k] if p < r else sub[k] - sub[i]) % 4
                    loc[scale * numbers[key] + v] ^= rays[i] ^ rays[k]
        rows.append(loc)
    mixed = []
    for gate in gates:
        for columns in zip(*(rows[i] for i in np.flatnonzero(gate))):
            val = 0
            for item in columns:
                val ^= item
            mixed.append(val)
    return lags, base, mixed


def predicted(channels, gates, lags, relative):
    # Signed histogram of phase differences at the retained lags.
    per = []
    for channel, m in zip(channels, relative):
        u, v, q = np.array([t[:3] for t in channel]).T

        def diff(z):
            return z[:, None] - z[None, :]

        cell = (diff(v) % N * N + diff(u) % N) * 16 + diff(q + m) % 16
        hist = np.bincount(cell.ravel(), minlength=N * N * 16).reshape(-1, 16)[lags]
        per.append(hist[:, :8] - hist[:, 8:])
    return np.einsum("ij,jkl->ikl", gates, np.array(per))


def eliminate(rows, target, n):
    pivots = {}
    for row, t in zip(rows, target.ravel()):
        right = int(t) & 1
        while row:
            col = row.bit_length() - 1
            if col not in pivots:
                pivots[col] = (row, right)
                break
            v, b = pivots[col]
            row ^= v
            right ^= b
        else:
            assert not right
    free = [i for i in range(n) if i not in pivots]
    print("Screen constraints", len(rows), "rank", len(pivots), "unknowns", n)
    assert len(free) <= 6
    for bits in range(1 << len(free)):
        state = sum(1 << v for j, v in enumerate(free) if bits >> j & 1)
        for k in range(n):
            if k in pivots:
                row, right = pivots[k]
                state |= (((row & state).bit_count() ^ right) & 1) << k
        yield state


def slices(channels, word):
    offsets = []
    for c in channels:
        offsets.append(np.array([0] + [(word >> k) & 1 for k in range(len(c) - 1)]))
        word >>= len(c) - 1
    return offsets


def screen(channels, gates, hist):
    lags, dim, rows = incidence(channels, gates)
    hist = np.asarray(hist)
    offsets = [np.zeros(len(c), int) for c in channels]
    for bit in [1, 2]:
        ref = predicted(channels, gates, lags, offsets)
        subset = (np.arange(8) & bit) > 0
        rhs = (hist - ref)[:, :, subset].sum(axis=2) % 2
        (low,) = eliminate(rows, rhs, dim)
        for j, channel in enumerate(channels):
            u, v = np.array([t[:2] for t in channel]).T
            offset = (
                np.array([u, v, u * v]).T @ [(low >> (3 * j + k)) & 1 for k in range(3)]
            ) * bit
            offsets[j] += offset - offset[0]
    lags, dim, rows = incidence(channels, gates, offsets)
    ref = predicted(channels, gates, lags, offsets)
    rhs = (hist - ref)[:, :, 4:] % 2
    (low,) = eliminate(rows, rhs, dim)
    for a, b in zip(offsets, slices(channels, low)):
        a += b * 4
    ref = predicted(channels, gates, lags, offsets)
    assert not np.any((hist - ref) % 2)
    rhs = ((hist - ref) // 2).reshape(len(gates), len(lags), 2, 4).sum(axis=2) % 2
    for j in range(len(gates)):
        for i, lag in enumerate(lags):
            y, x = divmod(lag, N)
            for k in range(4):
                if (ref[j, i, k] + ref[j, i, k + 4]) % 2:
                    rows[4 * (j * len(lags) + i) + k] |= ((x & 1) + 2 * (y & 1)) << (
                        dim + 2 * j
                    )
    valid = []
    for state in eliminate(rows, rhs, dim + 2 * len(gates)):
        high = slices(channels, state)
        ready = [(a + 8 * b) % 16 for a, b in zip(offsets, high)]
        valid.append(ready)
    # Residual half-period shifts in an individual port can be absorbed
    # in its unknown tilt. Certify equivalence, then fix the first gauge.
    print("Relative phase gauges", len(valid))
    result = valid[0]
    for other in valid[1:]:
        for c, m, n in zip(channels, result, other):
            uv = np.array([x[:2] for x in c])
            assert any(
                np.all((n - m - (uv - uv[0]) @ [i, j]) % 16 == 0)
                for i in (0, 8)
                for j in (0, 8)
            )
    return result
