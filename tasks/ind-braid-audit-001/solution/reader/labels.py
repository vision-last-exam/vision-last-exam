"""Fix a port phase gauge and recover the signed three-level calibration maps."""

import numpy as np

VIEWS = ((0, 0), (-1, 3), (1, 3), (-1, -1), (-3, 0), (3, 0), (-1, -2), (0, 3))


def split(points, relative, banks):
    u, v = np.array([a[:2] for a in points], int).T
    design = np.array([u, v, u * v])
    choices = np.indices((16, 16, 16)).reshape(3, -1).T
    low = (relative - choices @ design) % 4
    choices = choices[(low == low[:, :1]).all(axis=1)]
    for b in range(4):
        use = banks == b
        vals = (relative[use] - choices @ design[:, use]) % 16
        count = 1 + np.count_nonzero(np.diff(np.sort(vals, axis=1), axis=1), axis=1)
        choices = choices[count <= 3]
    assert len(choices) == 1
    delays = (relative - choices[0] @ design) % 16
    levels = []
    labels = np.zeros_like(delays)
    for b in range(4):
        use = banks == b
        spread, labels[use] = np.unique(delays[use], return_inverse=True)
        assert 1 <= len(spread) <= 3
        if len(spread) < 3:
            print(
                "Number of observed levels on a partially exercised bank", len(spread)
            )
            # Keep observed levels at their current indices. Unused levels do
            # not occur in the linear constraints or the final comparison.
            unused = np.setdiff1d(spread[0] % 4 + 4 * np.arange(4), spread)
            spread = np.r_[spread, unused[: 3 - len(spread)]]
        levels.append(spread)
    return choices[0], levels, labels


def resolve(equations):
    # Use offset columns first so free digits are constrained slopes when possible.
    a = equations.copy() % 3
    pivots = []
    r = 0
    for j in range(512):
        pos = np.flatnonzero(a[r:, j])
        if not len(pos):
            continue
        k = pos[0] + r
        a[[r, k]] = a[[k, r]]
        a[r] = a[r] * a[r, j] % 3
        factors = a[:, j].copy()
        factors[r] = 0
        a = (a - factors[:, None] * a[r]) % 3
        pivots.append(j)
        r += 1
    assert not a[r:, -1].any()
    free = sorted(set(range(512)) - set(pivots))
    print(
        "Calibration equations",
        len(a),
        "rank",
        r,
        "free dimensions",
        len(free),
        "free offsets",
        sum(k < 256 for k in free),
        flush=True,
    )
    # Enumerate all legal values for each half of the free slopes. Bit sets
    # index the right half. A pivot slope may not vanish modulo three.
    assert min(free) >= 256
    left, right = free[: len(free) // 2], free[len(free) // 2 :]
    select = np.flatnonzero(np.array(pivots) >= 256)

    def options(f):
        return 1 + ((np.arange(1 << len(f))[:, None] >> np.arange(len(f))) & 1)

    X, Y = options(left), options(right)
    b = (a[select, -1] - X @ a[select][:, left].T) % 3
    c = (Y @ a[select][:, right].T) % 3
    masks = [
        [
            int.from_bytes(np.packbits(col != i, bitorder="little").tobytes(), "little")
            for i in range(3)
        ]
        for col in c.T
    ]
    all_y = (1 << len(Y)) - 1
    for xx, row in zip(X, b):
        allowed = all_y
        for mask, index in zip(masks, row):
            allowed &= mask[index]
            if not allowed:
                break
        while allowed:
            bit = allowed & -allowed
            allowed -= bit
            sol = np.zeros(512, int)
            sol[left] = xx
            sol[right] = Y[bit.bit_length() - 1]
            sol[pivots] = (a[:r, -1] - a[:r, free] @ sol[free]) % 3
            assert np.all(sol[256:] != 0)
            yield sol


def calibrations(ports, labels):
    rows = np.zeros((140, 513), int)
    for q, row in enumerate(rows):
        for i, s in [
            (8256 + q, 1),
            ((103 * q + 19) % 8256, -1),
            ((221 * q + 817) % 8256, -1),
        ]:
            j = ports[i]
            row[j] += s
            row[256 + j] += s * labels[i]
        row[-1] = q % 3
    # Each oriented line closes. The sum of its differences must vanish.
    loops = []
    for k in range(24):
        for j in range(COUNTS[k // 6]):
            row = np.zeros(513, int)
            for i in cycle(j, k):
                a = ports[i]
                row[a] += 1
                row[256 + a] += labels[i]
            loops.append(row)
    return list(resolve(np.vstack((rows, loops))))


COUNTS = (13, 14, 24, 5)


def line(j, g):
    u = j % 172
    x, y = u % 13, u // 13
    return (
        x,
        y,
        (u + (1 + u // 24) * (j // 172)) % 24,
        (2 * x + y + 2 * (j // 172)) % 5,
    )[g]


def cycle(j, k):
    return [t * 24 + k for t in range(344) if line(t, k // 6) == j]


def order(channels, delays):
    cloud = sorted(
        (v, u, view, j, k)
        for j, points in enumerate(channels)
        for k, (u, v, _, view) in enumerate(points)
    )
    ordered = np.array(cloud)[(np.arange(8396) * 2821 + 103) % 8396]
    ports, idx = ordered[:, 3:].T
    labels = np.zeros(len(ordered), int)
    plate = []
    for j, (points, d) in enumerate(zip(channels, delays)):
        bank = np.empty(len(points), int)
        mask = np.flatnonzero(ports == j)
        bank[idx[mask]] = mask % 4
        c, levels, code = split(points, d, bank)
        labels[mask] = code[idx[mask]]
        plate.append((c, levels))
    return (ports, idx, labels), plate
