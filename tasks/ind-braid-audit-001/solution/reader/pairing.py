"""Spectral pairing, line registration and coefficient recovery from public scans."""

from itertools import permutations

import numpy as np
from scipy.spatial import cKDTree

N = 46
EPS = 1 / (2 * 6 * 36**2)
TOL = EPS + 1e-8
UNIT = np.exp(2j * np.pi * np.arange(N) / N)


def split(x, y):
    return np.stack([(x + y) * 0.5, (x - y) / np.sqrt(2)], axis=-1)


def wrap(z):
    return np.remainder(z, 1.0) % 1.0


class Dictionary:
    def __init__(self, m):
        assert 16 * m * TOL < 1
        print(f"Maximum pair bound {m}, norm test {16 * m * TOL:.6f} < 1")
        c, s = np.cos(np.pi / 8), np.sin(np.pi / 8)
        d, e = np.mgrid[-m : m + 1, -m : m + 1]
        keep = (abs(d) + abs(e)) <= m
        d, e = d[keep], e[keep]
        self.d, self.e = d, e
        self.basis = split(c * d + s * e, s * d - c * e)
        self.tree = cKDTree(wrap(self.basis), boxsize=1.0)
        self.radius = np.sqrt(3) * TOL + 1e-9

    def possible(self, x, y):
        target = wrap(split(x, y))
        distances, _ = self.tree.query(target, distance_upper_bound=self.radius)
        return np.isfinite(distances)

    def decode(self, x, y, bounds):
        target = split(x, y)
        sets = self.tree.query_ball_point(wrap(target), self.radius)
        answer = []
        for obs, ids, size in zip(target, sets, bounds):
            hits = []
            for i in ids:
                a, b = np.rint(obs - self.basis[i])
                d, e = self.d[i], self.e[i]
                if abs(a) + abs(b) + abs(d) + abs(e) > size:
                    continue
                da, db = obs - self.basis[i] - (a, b)
                if abs(da) + abs(db) / np.sqrt(2) <= TOL:
                    hits.append([int(a), int(b), d, e])
            if not hits:
                return None
            assert len(hits) == 1
            answer.append(hits[0])
        return np.array(answer, dtype=int)


def axis_candidates(book, traces1, traces3):
    # Each row of traces is an axis cut through the correlation of one candidate.
    # Simultaneous half-period shifts negate alternate lags. We fix the first
    # offset modulo 23 and retain both signs for the second exposure.
    rows1 = np.repeat(np.arange(len(traces1)), N // 2)
    rows3 = np.repeat(np.arange(len(traces3)), N)
    off1 = np.tile(np.arange(N // 2), len(traces1))
    off3 = np.tile(np.arange(N), len(traces3))
    r, t = np.indices((len(rows1), len(rows3))).reshape(2, -1)
    for k in (1, 2, 3, 5, 7, 11, 13, 17, 19):
        if not len(r):
            break
        a = traces1[rows1[r], k] * UNIT[off1[r] * k % N]
        b = traces3[rows3[t], k] * UNIT[off3[t] * k % N]
        good = book.possible(a.real, b.real)
        loc = np.flatnonzero(good)
        loc = loc[book.possible(a.imag[loc], -b.imag[loc])]
        r, t = r[loc], t[loc]
    return list(zip(rows1[r], rows3[t], off1[r], off3[t]))


def candidates(book, frames, lags, bound):
    spectra = np.fft.ifft2(frames)
    k = np.arange(N)
    y, x = divmod(np.array(lags), N)
    pairs = {}
    vertical = 0
    tested = 0
    for i, j in permutations(range(10), 2):
        beta = axis_candidates(book, spectra[i, None, :, 0], spectra[j, None, :, 0])
        if not beta:
            continue
        vertical += 1
        trace = np.arange(-5, 6)[:, None] * k % N
        alpha = axis_candidates(book, spectra[i, trace, k], spectra[j, trace, k])
        for _, _, b1, b3 in beta:
            for di, dj, a1, a3 in alpha:
                d1, d3 = di - 5, dj - 5
                red = spectra[i, (y + d1 * x) % N, x] * UNIT[(a1 * x + b1 * y) % N]
                uv = spectra[j, (y + d3 * x) % N, x] * UNIT[(a3 * x + b3 * y) % N]
                tested += 1
                real = book.decode(red.real, uv.real, bound)
                if real is None:
                    continue
                imag = book.decode(red.imag, -uv.imag, bound)
                if imag is None:
                    continue
                # The real coefficients cover all phase classes except ±i.
                # The constant term from the imaginary part supplies those.
                counts = (real.sum(axis=1) + imag[:, 0]) % 2
                # Signed residues V[r] = H[r] - H[r+8], independent of overall phase.
                a, b, d, e = real.T
                ap, bp, dp, ep = imag.T
                coeff = np.stack(
                    [2 * a, d + ep, b + bp, e + dp, 2 * ap, dp - e, bp - b, ep - d],
                    axis=1,
                )
                if np.any(coeff % 2):
                    continue
                coeff //= 2
                poses = ((i, a1, b1, d1), (j, a3, b3, d3))
                pairs.setdefault((i, j), []).append((poses, counts, coeff))
    print(f"Ordered pairs passing column filter {vertical}, joint hypotheses {tested}")
    assert len(pairs) == 5 and len({p for pair in pairs for p in pair}) == 10
    yield from pairs.items()
