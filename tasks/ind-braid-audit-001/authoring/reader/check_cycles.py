"""Independent finite check of all switch words given calibrated differences.

Work directly in third-cycle ticks after removing the known launch terms.
Use the manufacturing record to *form* differences, then retain only
differences, before checking uniqueness. No image processing is used here.
"""

from random import Random

import numpy as np


def signatures():
    rng = Random(602917)
    # State in the columns is the mode *before* a pass through one switch.
    mode = np.broadcast_to(np.arange(24, dtype=np.uint8), (65536, 24)).copy()
    words = np.arange(65536, dtype=np.uint16)
    delay = np.zeros_like(mode)
    for step in range(32):
        perm = np.asarray(rng.sample(range(32), 32), dtype=np.uint8)
        # Extract a two-bit port pair shared by four scans of this module.
        pair = ((words >> (2 * (step % 8))) & 3).astype(np.uint8)
        hit = np.where(mode < 16, pair[:, None] & 1, pair[:, None] >> 1)
        mode ^= hit
        delay += mode % 3
        mode = perm[mode]
    return (delay % 3).reshape(65536, 4, 6).astype(np.int8)


def packed(values):
    return values @ (3 ** np.arange(values.shape[-1], dtype=np.int64))


def lot():
    rng = Random(7319521)
    return np.array([rng.randrange(65536) for _ in range(344)])


def layout():
    half, slot = np.divmod(np.arange(344), 172)
    row, col = np.divmod(slot, 13)
    shift = half * (1 + slot // 24)
    return np.column_stack(
        (col, row, (slot + shift) % 24, (2 * col + row + 2 * half) % 5)
    )


def observed(words, table, labels):
    """Simulate adjacent comparisons and integrate each with zero first value."""
    out = np.zeros((344, 4, 6), dtype=np.int8)
    for family, group in enumerate(labels.T):
        for line in np.unique(group):
            js = np.flatnonzero(group == line)
            signals = table[words[js], family]
            delta = (signals - np.roll(signals, -1, axis=0)) % 3
            assert not (delta.sum(0) % 3).any()
            out[js[1:], family] = -delta[:-1].cumsum(0) % 3
    return out


def relations(table, relative, labels):
    # Find both words for all possible assignments to the first word.
    # The first two families together have 12 trits. Use sorted lookup,
    # retaining *all* words at a repeated signature.
    prefix = table[:, :2].reshape(-1, 12)
    order = packed(prefix).argsort()
    keys = packed(prefix[order])
    edges = {}
    sizes = []
    for i in range(172):
        j = i + 172
        assert np.array_equal(labels[i, :2], labels[j, :2])
        need = packed((prefix + (relative[j, :2] - relative[i, :2]).ravel()) % 3)
        lo = np.searchsorted(keys, need)
        count = np.searchsorted(keys, need, side="right") - lo
        ids = np.flatnonzero(count)
        x = np.repeat(ids, count[ids])
        y = order[np.concatenate([np.arange(lo[u], lo[u] + count[u]) for u in ids])]
        sizes.append(len(x))
        a, b = labels[[i, j], 2]
        assert a != b and (a, b) not in edges
        p, q = [packed((table[t, 2] - relative[n, 2]) % 3) for t, n in ((x, i), (y, j))]
        edges[a, b] = np.unique(729 * p + q)
        edges[b, a] = np.unique(729 * q + p)
    assert len(edges) == 344
    print("candidate word pairs per edge", min(sizes), max(sizes))
    return edges


def origins(edges):
    # Condition on the possible pairs at one edge, eliminating triangles
    # by intersecting the sparse adjacency lists of a shared neighbor.
    first = edges[0, 1]
    x, y = first // 729, first % 729
    nodes = range(24)
    counts = [len(first)]
    for c in nodes:
        if (0, c) not in edges or (1, c) not in edges:
            continue
        d, e = edges[0, c], edges[1, c]

        def neighbors(t):
            z = [set() for _ in range(729)]
            for p in t:
                z[p // 729].add(p % 729)
            return z

        left, right = neighbors(d), neighbors(e)
        keep = [not left[i].isdisjoint(right[j]) for i, j in zip(x, y)]
        x, y = x[keep], y[keep]
        counts.append(len(x))
    print("survivors on edge (0,1)", counts)
    assert len(x) == 1
    domains = [set(range(729)) for _ in nodes]
    domains[0] = {x[0]}
    domains[1] = {y[0]}
    while True:
        start = sum(map(len, domains))
        for (a, b), codes in edges.items():
            if len(domains[a]) != 1:
                continue
            value = next(iter(domains[a]))
            domains[b].intersection_update(codes[codes // 729 == value] % 729)
        assert all(domains)
        if sum(map(len, domains)) == start:
            break
    assert all(len(d) == 1 for d in domains)
    return (
        np.array([next(iter(d)) for d in domains])[:, None] // (3 ** np.arange(6)) % 3
    )


def audit():
    table, labels = signatures(), layout()
    assert len(np.unique(packed(table.reshape(65536, 24)))) == 65536
    relative = observed(lot(), table, labels)
    offset = origins(relations(table, relative, labels))
    keys = packed(table[:, 2])
    targets = packed((relative[:, 2] + offset[labels[:, 2]]) % 3)
    pool = [np.flatnonzero(keys == t) for t in targets]
    for g in (0, 1, 3):
        for k in np.unique(labels[:, g]):
            ids = np.flatnonzero(labels[:, g] == k)
            options = {j: packed((table[pool[j], g] - relative[j, g]) % 3) for j in ids}
            allowed = set.intersection(*(set(v) for v in options.values()))
            for j in ids:
                pool[j] = pool[j][np.isin(options[j], list(allowed))]
        print("family", g, "largest surviving domain", max(map(len, pool)))
    assert all(len(p) == 1 for p in pool)
    assert np.array_equal(np.concatenate(pool), lot())
    print("344 unique module words conditional on calibrated phase differences")


if __name__ == "__main__":
    audit()
