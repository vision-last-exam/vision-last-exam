"""Estimate actual wrap retardation and optical runout from recovered fields."""

import cv2
import numpy as np


def slot_table(plane, occupants):
    """For each course, retain the identity, signed travel and group size."""
    stream = occupants(plane)
    result = []
    for row in plane:
        entries = []
        for n, _ in row:
            ids, _ = next(stream)
            entries.extend((tow, n - 1 - 2 * j, n) for j, tow in enumerate(ids))
        result.append(entries)
    return np.array(result)


def measure(views, planes, sections, decode, register, basis, occupants, audit=None):
    tracks = slot_table(planes[0], occupants)
    gram = np.zeros((64, 64))
    rhs = np.zeros(64)
    angles = [[] for _ in range(32)]

    def sample(signal, rows, f1, f2, a, b):
        """A section callback after geometric registration and rotator recovery."""
        src = np.stack([signal.real, signal.imag], axis=-1).astype(np.float32)

        def target(x, y):
            # Invert the estimated mapping to locate a nominal position.
            X, Y = x, y
            for _ in range(10):
                x = X - basis(x, Y, f2) @ b
                y = Y - basis(x, y, f1) @ a
            return x, y

        def read(x, y):
            p = np.stack((x, y), axis=-1).astype(np.float32)
            v = cv2.remap(src, p, None, cv2.INTER_LINEAR)
            return v[..., 0] + 1j * v[..., 1]

        k, i = np.indices((len(rows), 32)).reshape(2, -1)
        ids, d, n = tracks[start : start + len(rows)].reshape(-1, 3).T

        # The transverse integral over the entire width has phase 2L+B
        # for straight tows. Include isolated portions of the middle tow
        # of each triple, staying away from the junction and transitions.
        for keep, offsets in [
            (n == 1, np.arange(6, 54)),
            ((n == 3) & (d == 0), np.r_[5:14, 46:55]),
        ]:
            yy = k[keep, None] * 60 + offsets
            X = np.broadcast_to(21 + 43 * i[keep, None], yy.shape).ravel()[:, None]
            X = X + np.arange(-13, 14)[None, :]
            u, v = target(X, np.broadcast_to(yy.ravel()[:, None], X.shape))
            z = read(u, v).reshape(len(yy), len(offsets), -1).sum((1, 2))
            for idx, ph in zip(ids[keep], z):
                angles[idx].append(ph)

        # Each slot offers two edges near each course boundary. On the outer
        # courses a field stop can vignette the endpoints, so use the interior
        # courses for the runout fit. All 27 sections contribute.
        fractions = np.r_[3:9, 51:57] / 60
        t = np.tile(fractions, len(k))
        k, i, ids, d = np.repeat([k, i, ids, d], len(fractions), axis=1)
        use = (k > 0) & (k < 15)
        k, i, ids, d, t = [v[use] for v in (k, i, ids, d, t)]
        Y = k * 60 + 60 * t - 0.5
        sl = d * np.sin(np.pi * t) * 43 * np.pi / 120
        X = 21 + i * 43 + 43 * d * (1 - np.cos(np.pi * t)) / 2
        edge = np.hypot(1, sl) * 9.5
        x0, y0 = target(X, Y)
        xl, _ = target(X - edge, Y)
        xr, _ = target(X + edge, Y)
        y0 = y0.round()

        # Interpolate the half-height crossing relative to the local return.
        bounds = np.stack([xl, xr], 1)
        u = (bounds[..., None] + np.arange(-6, 7)).reshape(len(xl), -1)
        v = np.broadcast_to(y0[:, None], u.shape)
        amp = abs(read(u, v)).reshape(len(xl), 2, -1)
        edge_sign = np.array([-1, 1])
        ref = abs(
            read(
                x0[:, None] + np.arange(-3, 4),
                np.broadcast_to(y0[:, None], (len(xl), 7)),
            )
        ).mean(1)
        pos = np.argmin(
            abs(amp - ref[:, None, None] * 0.5) + np.abs(np.arange(-6, 7)) * 0.8, 2
        )
        ok = (pos > 0) & (pos < 12)
        left = np.clip(pos - 1, 0, 10)
        lo = np.take_along_axis(amp, left[..., None], 2)[..., 0]
        hi = np.take_along_axis(amp, left[..., None] + 2, 2)[..., 0]
        ok &= (lo - hi) * edge_sign > 12
        r = np.clip((ref[:, None] * 0.5 - lo) / (hi - lo + 1e-5), 0, 1)
        x = (bounds + left - 6 + 2 * r)[ok]
        row, sg = np.where(ok)
        s = edge_sign[sg]
        d, ids, i, k, y = [v[row] for v in (d, ids, i, k, y0)]

        # Linearize the two displacements jointly. The derivative with
        # respect to height includes the slope and changing apparent width.
        V = basis(x, y, f1)
        for _ in range(4):
            Y = y + V @ a
            U = basis(x, Y, f2)
            t = (Y + 0.5) / 60 - k
            sl = d * 43 * np.pi / 120 * np.sin(np.pi * t)
            sp = d * 43 * (np.pi / 60) ** 2 / 2 * np.cos(np.pi * t)
            edge = np.hypot(1, sl) * 9.5
            X = 21 + i * 43 + 43 * d * (1 - np.cos(np.pi * t)) / 2 + s * edge
            res = x + U @ b - X
            rate = (
                (basis(x, Y + 0.01, f2) - U) @ b / 0.01
                - sl
                - s * 9.5 * sl * sp / np.hypot(1, sl)
            )
            D = np.hstack([U, V * rate[:, None]])
            weight = np.minimum(1, 0.58 / (abs(res) + 1e-7))
            v = np.linalg.lstsq(D * weight[:, None], -weight * res, rcond=1e-6)[0]
            b += v[: len(b)]
            a += v[len(b) :]

        # Regress the two quadratures per tow after projecting out every
        # section-specific nuisance direction. Rear images have already
        # been mirrored, so their horizontal residuals reverse sign.
        wave = np.zeros((len(x), 64))
        arg = 2 * (t + k + start)
        wave[np.arange(len(x)), ids] = np.sin(arg)
        wave[np.arange(len(x)), ids + 32] = np.cos(arg)
        wave *= -1 if side else 1
        loss = (D * weight[:, None]).T
        partial = wave - D @ np.linalg.solve(loss @ D, loss @ wave)
        A = partial.T @ (wave * weight[:, None])
        v = partial.T @ (res * weight)
        gram[:] += A
        rhs[:] += v
        if audit is not None:
            audit.append((side, len(x), A, v))

    for index, side, start in sections:
        img = views[index]
        if register(img)[1] != side:
            img = img[::-1, ::-1]
        decode(img, probe=sample)
    theta = np.linalg.solve(gram, rhs)
    wave = theta[:32] + 1j * theta[32:]
    tilt = np.arctan(np.pi * 43 / 60)

    def bend(v):
        # The three lay settings have separated doubled phases. A peak
        # below 17 degrees cannot change which setting is nearest.
        a = np.angle(np.sum(v))
        return min(
            (np.angle(np.exp(1j * (a - 2 * k * tilt))) for k in (-1, 0, 1)), key=abs
        )

    return np.array([bend(v) for v in angles]), np.angle(wave), abs(wave)
