"""Recover the fixed cross-panel connections from the measured pair parities."""

import numpy as np
from pairing import Dictionary, N, candidates
from scipy.optimize import linear_sum_assignment


def pack(values):
    return int.from_bytes(
        np.packbits(values % 2, bitorder="little").tobytes(), "little"
    )


def panel(a, u):
    return (u - min(7 * a, 0)) * 3 // (32 + 7 * abs(a))


def links(i, j, k):
    # A relay occupies 192 bits: three 8 x 8 matrices LM, LR, MR.
    return (1 << (8 * i + j)) | (1 << (64 + 8 * i + k)) | (1 << (128 + 8 * j + k))


def interactions(views, lags):
    # Each possible port (i,j,k) contributes three socket pair indicators.
    # Keep its observable lag count and its latent indicators as a pair.
    for index, ((a, _), slots) in enumerate(views):
        circles = np.zeros((3, 8, N, N))
        for (u, v), s in slots.items():
            circles[panel(a, u), s, v % N, u % N] += 1
        f = np.fft.fft2(circles)
        for i in range(8):
            for j in range(8):
                for k in range(8):
                    if (i < 6) != (k < 6):
                        continue
                    amp = f[0, i] + f[1, j] + f[2, k]
                    corr = np.fft.ifft2(abs(amp) ** 2).real.ravel()[lags]
                    assert np.max(abs(corr - np.rint(corr))) < 1e-7
                    yield (
                        index * 8 + i,
                        index * 8 + j,
                        np.rint(corr).astype(int),
                        links(i, j, k) << (192 * index),
                    )


def add(basis, row, word=0):
    """Eliminate a binary column, carrying its associated incidence word."""
    while row:
        col = row.bit_length() - 1
        if col not in basis:
            basis[col] = (row, word)
            return 0
        pivot, extra = basis[col]
        row ^= pivot
        word ^= extra
    return word


def small_matchings():
    # L and R each have two sockets in the second group. A socket of L
    # may be closed, or joined to one M and one R, without reusing either.
    choices = [0]
    for i in (6, 7):
        more = []
        for prefix in choices:
            for j in range(8):
                for k in (6, 7):
                    # Prefix may contain an active connection from L6.
                    if prefix & ((1 << (48 + j)) | (1 << (112 + k))):
                        continue
                    more.append(prefix | links(i, j, k))
        choices.extend(more)
    assert len(set(choices)) == len(choices) == 145
    return choices


def small_lm(word, relay):
    return (word >> (192 * relay + 8 * 6)) & 65535


class IncidenceBasis(dict):
    """A section of the measured parity map plus its full 48-bit kernel."""

    def prepare(self, kernel):
        choices = small_matchings()
        mask = 0
        for target in choices:
            mask |= target
        self.mask = mask | (mask << 192)
        self.projected = {}
        self.free = [0]
        for word, _ in kernel.values():
            extra = add(self.projected, word & self.mask, word)
            if extra:
                self.free += [v ^ extra for v in self.free]
        assert len(self.free) == 1 << (len(kernel) - len(self.projected))
        print(
            "Two small groups rank", len(self.projected), "free choices", len(self.free)
        )

        # Enumerate every legal pair of small-group matchings, then the
        # unresolved kernel directions. Cache a 16-bit test for relay three.
        self.targets = [a | (b << 192) for a in choices for b in choices]
        self.lifts = [self.lift(t) for t in self.targets]
        self.valid = np.zeros(65536, dtype=bool)
        self.valid[[small_lm(t, 0) for t in choices]] = True
        self.lm_tags = np.array(
            [[small_lm(v ^ k, 2) for k in self.free] for v in self.lifts],
            dtype=np.uint16,
        )

    def lift(self, target):
        # Use a linear extension even for unreachable projections.
        # The exact target comparison below rejects those projections.
        delta = 0
        for i in sorted(self.projected, reverse=True):
            row, extra = self.projected[i]
            if (target >> i) & 1:
                target ^= row
                delta ^= extra
        return delta

    def possible_words(self, word):
        base = word ^ self.lift(word)
        lookup = small_lm(base, 2)
        for i, j in zip(*np.nonzero(self.valid[self.lm_tags ^ lookup])):
            candidate = base ^ self.lifts[i] ^ self.free[j]
            if candidate & self.mask == self.targets[i]:
                yield candidate


def matchings(views, lags):
    basis = IncidenceBasis()
    kernel, latent = {}, {}
    # Maximize over R locally, keeping only L-M uniqueness globally.
    upper = np.full((len(lags), 64, 64), -10000, dtype=np.int32)
    for i, j, counts, word in interactions(views, lags):
        upper[:, i, j] = np.maximum(upper[:, i, j], counts)
        add(latent, word)
        add(kernel, add(basis, pack(counts), word))
    print(
        "Panel ranks (observed, incidence, kernel)",
        len(basis),
        len(latent),
        len(kernel),
    )
    assert len(basis) == len(lags) == 1056
    # Matching ranks certify that each incidence word has one parity vector.
    assert len(latent) == len(basis) + len(kernel) == 1104
    basis.prepare(kernel)
    # 33 dummy rows and columns force a matching of exactly 31 true edges.
    # A smaller physical setting can be extended by opening extra shutters.
    mat = np.zeros((97, 97), dtype=np.int32)
    mat[64:, 64:] = -10000
    bounds = []
    for costs in upper:
        mat[:64, :64] = costs
        r, c = linear_sum_assignment(mat, maximize=True)
        assert np.min(mat[r, c]) >= 0
        bounds.append(mat[r, c].sum())
    return basis, np.asarray(bounds)


def unpack(word):
    raw = np.frombuffer(word.to_bytes(192, "little"), dtype=np.uint8)
    pairs = np.unpackbits(raw, bitorder="little").reshape(8, 3, 8, 8).astype(int)
    if pairs.sum(axis=2).max() > 1 or pairs.sum(axis=3).max() > 1:
        return None
    lm, lr, mr = pairs.transpose(1, 0, 2, 3)
    if lm.sum() > 31 or not np.array_equal(lm.sum(axis=2), lr.sum(axis=2)):
        return None
    if lr[:, :6, 6:].any() or lr[:, 6:, :6].any():
        return None
    if not np.array_equal(lm.transpose(0, 2, 1) @ lr, mr):
        return None
    return pairs


def recover_all(basis, counts):
    # All 1,056 pivot columns exist. Reduction leaves a particular word.
    word = add(basis, pack(counts))
    for candidate in basis.possible_words(word):
        pairs = unpack(candidate)
        if pairs is not None:
            yield pairs


def recover(basis, counts):
    matches = list(recover_all(basis, counts))
    assert len(matches) <= 1, "Ambiguous panel connections"
    return matches[0] if matches else None


def calibrate(views, frames):
    views = sorted(views)
    lags = [
        y * N + x for y in range(N) for x in range(N) if (y, x) < ((-y) % N, (-x) % N)
    ]
    basis, bound = matchings(views, lags)
    book = Dictionary(int(bound.max()))
    poses, links, rhs = [], [], []
    for key, records in candidates(book, frames, lags, bound):
        valid = []
        for pose, counts, hist in records:
            for pairs in recover_all(basis, counts):
                valid.append((pose, pairs, hist))
        print(
            "Pair",
            tuple(i + 1 for i in key),
            "admissible poses",
            len(valid),
            "of",
            len(records),
        )
        assert len(valid) == 1
        pose, pairs, hist = valid[0]
        poses.append(pose)
        links.append(pairs)
        rhs.append(hist)
    observed = np.array(links)
    union = observed.max(axis=0)
    assert np.all(union.sum(axis=2) == 1) and np.all(union.sum(axis=3) == 1)
    assert np.array_equal(union[:, 0].transpose(0, 2, 1) @ union[:, 1], union[:, 2])
    gates = observed[:, :, 0].sum(axis=3).reshape(5, 64)
    assert np.array_equal(
        gates[:, :, None] * union[:, 0].reshape(1, 64, 8),
        observed[:, :, 0].reshape(5, 64, 8),
    )
    connected = []
    for r, ((a, b), slots) in enumerate(views):
        wire = np.vstack(
            [np.arange(8), union[r, 0].argmax(axis=0), union[r, 1].argmax(axis=0)]
        )
        connected.append(
            ((a, b), {(u, v): int(wire[panel(a, u), k]) for (u, v), k in slots.items()})
        )
    return connected, poses, gates, rhs
