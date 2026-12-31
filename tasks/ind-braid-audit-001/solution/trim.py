"""Infer mirror wiring, service schedule and binary trim from optical phase."""

import numpy as np


def panel_record(taps, flipped):
    # 'recover' returns the decoder. Report the physical forward routing.
    if flipped:
        taps = taps[::-1, ::-1]
    table = taps[:46, :64].argsort(-1)
    digit = 2 * table[:, :, 0] + (table[:, :, 1] > table[:, :, 2])
    return ["".join(map(str, line)) for line in digit]


def cycle(score):
    order = [0, 1]
    while len(order) < len(score):
        unused = set(range(len(score))) - set(order)
        order.append(int(max(unused, key=lambda j: score[order[-1], j])))
    return np.array(order)


def bus(a):
    v = a.reshape(len(a), -1)
    v = v / np.linalg.norm(v, axis=1, keepdims=True)
    return cycle(v @ v.T).argsort()


def timing(y, aperture):
    # Normalize the power of the broadened low spatial frequencies before
    # correlating neighboring controller writes, which share two banks.
    spectrum = np.fft.fft2(y) / np.sqrt(abs(np.fft.fft2(aperture)) ** 2 + 1)
    pairs = np.fft.ifft2(spectrum[:, None] * spectrum[None].conj()).real.reshape(
        27, 27, -1
    )
    score = pairs.max(axis=2)
    energy = np.diag(score)
    order = cycle(score / np.sqrt(energy[:, None] * energy[None]))
    ids = pairs.argmax(axis=2)[np.roll(order, 1), order]
    shifts = np.array(np.unravel_index(ids, (48, 32))).T
    shifts[0] = 0
    return order, shifts.cumsum(axis=0) % [48, 32]


class Response:
    def __init__(self, kernel, origins):
        self.K = np.fft.fftn(kernel)
        self.origins = origins
        self.y, self.x = np.ogrid[:48, :32]

    def shift(self, a, sign):
        # sign=1 goes from physical bus order to D. sign=-1 goes back.
        i, j = sign * self.origins.T[:, :, None, None]
        return a[np.arange(27)[:, None, None], (self.y - i) % 48, (self.x - j) % 32]

    def shared(self, z):
        return self.shift(z, -1).mean(0)

    def lift(self, b):
        return self.shift(np.broadcast_to(b, self.K.shape), 1)

    def center(self, z):
        return z - self.lift(self.shared(z))

    def forward(self, v):
        return np.fft.ifftn(np.fft.fftn(v) * self.K).real

    def transpose(self, v):
        return np.fft.ifftn(np.fft.fftn(v) * self.K.conj()).real


def commands(t, op, audit=None):
    # Split the box-constrained response fit into a spectral least-squares
    # step, a clip step and a nuisance-baseline update.
    x, u, b = [np.zeros_like(t) for _ in range(3)]
    rho = 7.0
    for _ in range(100):
        z = (op.K.conj() * np.fft.fftn(t - b) + rho * np.fft.fftn(x - u)) / (
            abs(op.K) ** 2 + rho
        )
        field = np.fft.ifftn(z * op.K).real
        v = np.fft.ifftn(z).real
        u += 1.8 * v - 0.8 * x
        x = np.clip(u, -1, 1)
        u -= x
        b += 1.7 * op.lift(op.shared(t - field - b))
    c = np.where(x > 0, 1, -1)
    # The full impulse power is 68. Removing a static offset reduces this
    # by an amount that can depend on the write, but not on the address.
    gram = np.empty_like(t)

    def column(idx):
        impulse = np.zeros_like(t)
        impulse[idx] = 1
        return op.transpose(op.center(op.forward(impulse)))

    for e in range(27):
        idx = (e, 0, 0)
        gram[e] = column(idx)[e]
    diagonal = gram[:, :1, :1]
    if audit is not None:
        audit.update(rounded=c.copy(), adjusted_power=diagonal.copy())
    for step in range(600):
        r = op.center(t - op.forward(c))
        # One flip adds four times 'cost' to the squared residual.
        cost = op.transpose(r) * c + diagonal
        idx = np.unravel_index(cost.argmin(), cost.shape)
        if cost[idx] < -1.0e-6:
            c[idx] *= -1
            continue
        # Adjacent opposite signs with overlapping impulse responses may
        # be much cheaper to change together than independently.
        for k in np.argpartition(cost.ravel(), 16)[:16]:
            i = np.unravel_index(k, cost.shape)
            joint = cost + cost[i] + 2 * c * c[i] * column(i)
            j = np.unravel_index(joint.argmin(), cost.shape)
            if joint[j] < -1.0e-6:
                c[i] *= -1
                c[j] *= -1
                break
        else:
            # The spatial spreading of one write can mask a compact
            # alternating loop. Check both four-site plaquettes at every
            # position, using translation invariance within each write.
            for square in (
                ((0, 0), (0, 1), (1, 1), (1, 0)),
                ((0, -1), (-1, 0), (0, 1), (1, 0)),
            ):
                full = sum(np.roll(cost, (-dy, -dx), axis=(1, 2)) for dy, dx in square)
                for i, (y, x0) in enumerate(square):
                    term = np.roll(c, (-y, -x0), axis=(1, 2))
                    for yy, xx in square[:i]:
                        scale = gram[:, yy - y, xx - x0, None, None]
                        full += 2 * scale * term * np.roll(c, (-yy, -xx), axis=(1, 2))
                e, row, col = np.unravel_index(full.argmin(), full.shape)
                if full[e, row, col] < -1e-6:
                    for dy, dx in square:
                        c[e, (row + dy) % c.shape[1], (col + dx) % c.shape[2]] *= -1
                    break
            else:
                if audit is not None:
                    audit.update(steps=step, single_margin=float(4 * cost.min()))
                return c
    raise ArithmeticError("Trim fit has not converged")


def solve(phases, audit=None):
    obs = np.asarray(phases)
    # The coarse step and the arbitrary half-turn both vanish modulo 60.
    # The static offsets come back in the final piston estimates.
    reference = np.angle(np.mean(np.exp(1j * obs * np.pi / 30), 0)) * 30 / np.pi
    y = ((obs - reference + 30) % 60 - 30) / 0.52
    row = bus(y.transpose(1, 0, 2))
    col = bus(y.transpose(2, 0, 1))
    y = y[:, row.argsort()][:, :, col.argsort()]
    k = np.zeros_like(y)
    k[0, np.arange(-1, 2)[:, None], np.arange(-1, 2)] = 1
    k[0, 0, 0] += 2
    k[1:3] = k[0]
    k[3] = np.roll(k[0], (5, 7), axis=(0, 1))
    sweep, offsets = timing(y, k[0])
    op = Response(k, offsets)
    t = op.shift(y[sweep], 1)
    c = commands(t, op, audit)
    effect = op.forward(c)
    static = op.shared(t - effect)
    aligned = op.shift(effect, -1) + static
    estimate = aligned[sweep.argsort()][:, row][:, :, col] * 0.52 + reference
    phases = (60 * np.rint((obs - estimate) / 60) + estimate) % 360
    return {
        "row_bus": row.tolist(),
        "col_bus": col.tolist(),
        "origins": offsets.tolist(),
        "sweep": sweep.tolist(),
        "trim": [
            ["".join("+" if v > 0 else "-" for v in line) for line in epoch]
            for epoch in c
        ],
        "piston_deg": phases.tolist(),
    }
