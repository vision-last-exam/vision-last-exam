"""Invert state-dependent ray paths through intersecting cycles of polarity modules."""

import cv2
import numpy as np
from labels import COUNTS, calibrations, cycle, line, order


def relay_map(path):
    im = cv2.imread(str(path))
    n, _, _, pos = cv2.connectedComponentsWithStats(
        cv2.inRange(im, (190, 190, 190), (255, 255, 255))
    )
    assert n == 1025
    ij = np.rint((pos[1:] - 53) / 50).astype(int)
    u, v = (pos[1:] - (50 * ij + 53)).T
    labels = np.rint(np.arctan2(v, u) * 16 / np.pi).astype(int) % 32
    err = np.hypot(
        u - 16 * np.cos(labels * np.pi / 16), v - 16 * np.sin(labels * np.pi / 16)
    )
    print("Relay chart max spot error", err.max())
    assert err.max() < 0.5
    perm = np.full((32, 32), -1)
    perm[ij[:, 1], ij[:, 0]] = labels
    assert np.all(np.sort(perm) == np.arange(32))
    return perm.astype(np.uint8)


def signatures(guide):
    # A row represents all possible incident modes at one polarity module.
    words = np.arange(65536, dtype=np.uint16)[:, None]
    modes = np.broadcast_to(np.arange(32, dtype=np.uint8), (65536, 32)).copy()
    phase = np.zeros_like(modes)
    for t, perm in enumerate(guide):
        hit = ((words >> (2 * (t % 8) + (modes >> 4))) & 1).astype(np.uint8)
        modes ^= hit
        phase += modes % 3
        modes = perm[modes]
    return (phase % 3).reshape(65536, 4, 8)


def trits(a):
    return np.asarray(a, dtype=np.int64) @ (3 ** np.arange(a.shape[-1], dtype=np.int64))


def forward(sig):
    seq = np.empty((344, 24), int)
    for k in range(24):
        for n in range(COUNTS[k // 6]):
            modules = np.asarray(cycle(n, k)) // 24
            a = sig[modules, k].astype(int)
            seq[modules, k] = a - np.roll(a, -1)
    seq = seq.ravel()
    q = np.arange(140)
    checks = seq[(103 * q + 19) % 8256] + seq[(221 * q + 817) % 8256] + q
    return np.concatenate((seq, checks)) % 3


def integrate(obs):
    phases = np.zeros((344, 24), int)
    for k in range(24):
        for n in range(COUNTS[k // 6]):
            value = 0
            for a in cycle(n, k):
                phases[a // 24, k] = value
                value = (value - obs[a]) % 3
            assert value == 0
    return phases


def pair_tables(sig, base):
    # Two pages share exactly the same row and column labels. Test all
    # possible left words against the measured difference on 12 launches.
    brief = sig[:, :12].astype(int)
    codes = trits(brief)
    by_code = np.argsort(codes)
    hist = np.bincount(codes, minlength=3**12)
    pos = hist.cumsum() - hist
    graph = {}
    for j in range(172):
        b = j + 172
        request = trits((brief + base[b, :12] - base[j, :12]) % 3)
        n = hist[request]
        left = np.repeat(np.arange(len(codes)), n)
        right = by_code[
            np.repeat(pos[request] - n.cumsum() + n, n) + np.arange(len(left))
        ]
        a1 = trits((sig[left, 12:18] - base[j, 12:18]) % 3)
        a2 = trits((sig[right, 12:18] - base[b, 12:18]) % 3)
        i, k = line(j, 2), line(b, 2)
        m = np.zeros((729, 729), bool)
        m[a1, a2] = True
        assert (i, k) not in graph
        graph[i, k] = m
        graph[k, i] = m.T
    print(
        "Distinct phase pairs per edge",
        min(a.sum() for a in graph.values()),
        max(a.sum() for a in graph.values()),
    )
    return graph


def narrow(graph):
    # Each adjacent pair must admit a common value at every shared neighbor.
    # Bind one pair exactly, propagate singleton lines by intersection, and
    # repeat on any edges still not determined by that propagation.
    def bits(m):
        return [
            int.from_bytes(row.tobytes(), "little")
            for row in np.packbits(m, axis=1, bitorder="little")
        ]

    adjacent = [{b for a, b in graph if a == k} for k in range(24)]
    domain = np.ones((24, 729), bool)
    for (a, b), m in graph.items():
        if a > b or (domain[a].sum() == 1 and domain[b].sum() == 1):
            continue
        x, y = np.nonzero(m & domain[a, :, None] & domain[b, None, :])
        for c in sorted(adjacent[a] & adjacent[b]):
            l = bits(graph[a, c] & domain[c])
            r = bits(graph[b, c] & domain[c])
            ok = np.array([bool(l[i] & r[j]) for i, j in zip(x, y)], bool)
            x, y = x[ok], y[ok]
            if len(x) == 1:
                break
        assert len(x) > 0
        domain[a] &= np.bincount(x, minlength=729) > 0
        domain[b] &= np.bincount(y, minlength=729) > 0
        for _ in range(24):
            old = domain.copy()
            for (i, j), t in graph.items():
                if domain[i].sum() < 15:
                    domain[j] &= t[domain[i]].any(0)
            if np.array_equal(old, domain):
                break
        if domain.sum() == 24:
            break
    print("Remaining line origins", domain.sum(axis=1))
    assert (domain.sum(axis=1) == 1).all()
    return domain.argmax(axis=1)[:, None] // 3 ** np.arange(6) % 3


def recover(sig, obs, taps):
    base = integrate((obs - forward(taps)) % 3)
    origins = narrow(pair_tables(sig, base))
    labels = [line(j, 2) for j in range(344)]
    known = trits((base[:, 12:18] + origins[labels]) % 3)
    tags = trits(sig[:, 12:18])
    groups = [np.flatnonzero(tags == tag) for tag in known]
    for g in [0, 1, 3]:
        sl = slice(6 * g, 6 * g + 6)
        for n in range(COUNTS[g]):
            rows = np.asarray(cycle(n, 6 * g)) // 24
            opts = [trits((sig[groups[j], sl] - base[j, sl]) % 3) for j in rows]
            keep = set.intersection(*(set(x) for x in opts))
            assert keep
            for j, x in zip(rows, opts):
                groups[j] = groups[j][np.isin(x, list(keep))]
        print(
            "Word counts after family", g, min(map(len, groups)), max(map(len, groups))
        )
    assert all(len(x) == 1 for x in groups)
    words = np.concatenate(groups)
    assert np.array_equal(forward(sig[words] + taps), obs)
    return words


def tomography(channels, orders, guide, taps):
    (ports, idx, labels), plate = order(channels, orders)
    bank = 4 * ports + np.arange(len(ports)) % 4
    (x,) = calibrations(bank, labels)
    obs = (x[bank] + x[256 + bank] * labels) % 3
    sig = signatures(guide).reshape(65536, 32)[:, :24]
    words = recover(sig, obs, taps)
    phase = forward(sig[words] + taps)
    pred = (x[bank + 256] * (phase - x[bank])) % 3
    for p, k, r, j in zip(ports, idx, pred, bank):
        u, v, _, _ = channels[p][k]
        c, levels = plate[p]
        d = (c @ [u, v, u * v] + levels[j % 4][r]) % 16
        assert orders[p][k] == d
        orders[p][k] = d
    return words
