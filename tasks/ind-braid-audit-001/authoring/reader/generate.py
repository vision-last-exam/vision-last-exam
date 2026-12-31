"""Optical readout of the precharge selectors on the two banks per course."""

from random import Random

import cv2
import numpy as np

DIRECTIONS = ((0, 0), (-1, 3), (1, 3), (-1, -1), (-3, 0), (3, 0), (-1, -2), (0, 3))
W = H = 32
N = len(DIRECTIONS)
BINS = 46
SIDE = 36


def example():
    rng = Random(7319521)
    return [rng.randrange(65536) for _ in range(344)]


def primary(bus, sample):
    state = []
    for r in range(172):
        line = [""] * 32
        for n, tow in enumerate(bus["ring"]):
            word = sample[2 * r + n // 16]
            sign = 1 if (word >> (n % 16)) & 1 else -1
            coarse = 1 if bus["actuators"][r][tow - 1] == "+" else -1
            line[tow - 1] = "+" if sign * coarse == 1 else "-"
        state.append("".join(line))
    return state


def bundles():
    rng = Random(602917)
    return [rng.sample(range(32), 32) for _ in range(32)]


def probe(j, m, sample, bus, guide):
    course, side = divmod(j, 2)
    a = bus["ring"][(16 * side + m + bus["indexing"][course]) % 32]
    value = int(bus["actuators"][course][a - 1] == "+")
    p = m
    for t, row in enumerate(guide):
        p ^= (sample[j] >> (2 * (t % 8) + p // 16)) & 1
        value += p % 3
        p = row[p]
    return value % 3


def probes(sample, bus):
    guide = bundles()
    groups = [[[] for _ in range(m)] for m in (13, 14, 24, 5)]
    for j in range(344):
        h, u = divmod(j, 172)
        v, a = divmod(u, 13)
        for n, label in enumerate(
            [a, v, (u + h * (1 + u // 24)) % 24, (2 * a + v + 2 * h) % 5]
        ):
            groups[n][label].append(j)
    main = [None] * 8256
    for n, group in enumerate(groups):
        for loop in group:
            for k in range(n * 6, n * 6 + 6):
                a = [probe(j, k, sample, bus, guide) for j in loop]
                for u, j in enumerate(loop):
                    main[24 * j + k] = a[u] - a[(u + 1) % len(a)]
    for q in range(140):
        main.append(main[(103 * q + 19) % 8256] + main[(221 * q + 817) % 8256] + q % 3)
    return np.floor(3 * np.cos(np.pi * (np.array(main) / 3 + 1 / 12)) ** 2).astype(int)


def mapping(plates, sample, bus):
    keys = sorted((v, u, d) for d, p in enumerate(plates) for u, v in p)
    assert len(keys) == 8396
    tape = "".join("".join(x) for x in bus["trim"])

    cable = "".join(
        "".join(row[a - 1] for a in bus["ring"]) for row in bus["actuators"]
    )

    def adjust(i):
        return sum(cable[(i - h) % 5504] == "+" for h in (0, 32, 96)) + sum(
            tape[(i + 8396 * h) % 41472] == "+" for h in range(5)
        )

    return {
        keys[(i * 2821 + 103) % 8396]: (i % 4, m, adjust(i))
        for i, m in enumerate(probes(sample, bus))
    }


def hardware():
    # Generate the physical masks and exposure plan independently of the stack.
    rng = np.random.default_rng(55840)
    plates = []
    for a, b in DIRECTIONS:
        rays = dict.fromkeys(
            (x + a * z, y + b * z) for z in range(N) for y in range(H) for x in range(W)
        )
        port = rng.choice(9, size=len(rays), p=[0.2] + [0.1] * 8)
        plates.append({p: int(t) - 1 for p, t in zip(rays, port) if t})
    gates = rng.binomial(1, 0.39, (8, 64))
    for g in gates.T:
        if g.sum() < 2:
            g[rng.permutation(8)[:3]] = 1
    # The guard stop depends on geometry alone. Do not let a port alias itself.
    kept, lengths = [], []
    for (a, b), plate in zip(DIRECTIONS, plates):
        record, seen = {}, set()
        for (u, v), k in plate.items():
            folded = (u % BINS, v % BINS, k)
            if folded in seen:
                continue
            seen.add(folded)
            lengths.append(
                sum(0 <= u - a * z < W and 0 <= v - b * z < H for z in range(N))
            )
            record[u, v] = k
        kept.append(record)
    lengths = np.array(lengths)
    order = np.random.default_rng(7816).permutation(len(lengths))
    visible = iter((lengths >= 3) | ((lengths == 2) & (order < 0.31 * len(lengths))))
    plates = [{p: k for p, k in row.items() if next(visible)} for row in kept]
    return plates, gates[[0, 1, 2, 3, 5]]


def drivers():
    rng = Random(29782)
    return [
        [
            (
                [rng.sample(range(0, 16, 4), 3) for _ in range(4)],
                *(rng.randrange(16) for i in range(3)),
            )
            for _ in range(8)
        ]
        for _ in range(8)
    ]


def fields(plates, sample, harmonic, bus):
    powers = []
    levels = mapping(plates, sample, bus)
    for d, (plate, driver) in enumerate(zip(plates, drivers())):
        active = np.zeros((8, BINS, BINS), np.complex128)
        for (u, v), k in plate.items():
            table, wx, wy, wxy = driver[k]
            bank, m, shunt = levels[v, u, d]
            q = (
                u * u
                + v * v
                + u * v
                + wx * u
                + wy * v
                + wxy * u * v
                + table[bank][m]
                + shunt
            ) * harmonic
            active[k, v % BINS, u % BINS] += np.exp(1j * np.pi / 8 * (q % 16))
        powers.extend(abs(np.fft.fft2(active)) ** 2)
    return np.array(powers)


def detector(path, power):
    # The same optical well is digitized in 1,296 subpixels using a stepped bias.
    signal = power * 6
    assert 0 <= signal.min() and signal.max() <= 65535, signal.max()
    offsets = (np.arange(SIDE * SIDE).reshape(SIDE, SIDE) + 0.5) / SIDE**2
    pixels = np.floor(signal[:, None, :, None] + offsets[None, :, None, :]).astype(
        np.uint16
    )
    im = pixels.reshape(BINS * SIDE, -1)
    assert cv2.imwrite(str(path), im, [cv2.IMWRITE_PNG_COMPRESSION, 9])


def readout():
    rng = Random(245015)
    scans = [
        (j, h, rng.randrange(BINS), rng.randrange(BINS), rng.randint(-5, 5))
        for j in range(5)
        for h in (1, 3)
    ]
    rng.shuffle(scans)
    return scans


def scans(plates, sample, gates, bus):
    images = {
        h: np.einsum("ij,jkl->ikl", gates, fields(plates, sample, h, bus))
        for h in (1, 3)
    }
    y, x = np.indices((BINS, BINS))
    return np.array(
        [
            images[h][j, (y + beta) % BINS, (x + alpha + d * y) % BINS]
            for j, h, alpha, beta, d in readout()
        ]
    )


def microscope(plates):
    rng = Random(715338)
    local = []
    for (a, _), plate in zip(DIRECTIONS, plates):
        A, B, C = list(range(8)), list(range(8)), list(range(8))
        rng.shuffle(B)
        C = rng.sample(C[:6], 6) + rng.sample(C[6:], 2)
        labels = [A, B, C]
        local.append(
            {
                (u, v): labels[(u - min(0, 7 * a)) * 3 // (32 + 7 * abs(a))][k]
                for (u, v), k in plate.items()
            }
        )
    return local


def record(bus):
    bus["primary"] = primary(bus, example())


def generate(assets, bus):
    from .dial import chart
    from .pupil import render

    sample = example()
    plates, gates = hardware()
    chart(assets / "relay.png", bundles())
    surveyed = microscope(plates)
    for j, idx in enumerate(np.random.default_rng(1874).permutation(N)):
        render(assets / f"pupil_{j + 1}.png", DIRECTIONS[idx], surveyed[idx], 9329 + j)
    for i, frame in enumerate(scans(plates, sample, gates, bus)):
        detector(assets / f"scan_{i + 1:02d}.png", frame)
