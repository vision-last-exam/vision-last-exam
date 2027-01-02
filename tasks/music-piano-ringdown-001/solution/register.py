"""Register a random screen with independent subpixel stage errors."""

import numpy as np
from scipy.optimize import linprog


def components(A):
    B = [A]
    for ax in (1, 2):
        B.extend([np.roll(A, i, ax) for i in (-1, 1)])
    B.extend([np.roll(A, (i, j), (1, 2)) for i in (-1, 1) for j in (-1, 1)])
    return np.array(B).reshape(144, -1).astype(float)


def polish(A, y):
    # Infer signed subpixel shifts from the four neighboring cells.
    C = components(A)
    gram = C @ C.T
    rhs = C @ y.ravel()
    prior = np.r_[np.ones(16) * 0.81, np.ones(64) * 0.045, np.ones(64) * 0.0025]
    X = np.linalg.solve(gram + np.eye(144) * 0.1, rhs + 0.1 * prior).reshape(9, 16)
    p = np.array([X[4] - X[3], X[2] - X[1]]).T
    p[:, 0] += X[6] + X[8] - X[5] - X[7]
    p[:, 1] += X[7] + X[8] - X[5] - X[6]
    return p


def fields(A, p):
    # Positive stage motion mixes the current cell with the cell to
    # its left or above. Derivatives use the current quadrant.
    x, y = p.T[:, :, None, None]

    def axis(a, v, k):
        return np.where(v > 0, np.roll(a, 1, k) - a, a - np.roll(a, -1, k))

    dx = axis(A, x, 2)
    h = A + x * dx
    dy = axis(h, y, 1)
    result = h + y * dy
    J = np.concatenate([dx + y * axis(dx, y, 1), dy]).reshape(32, -1).T
    return result, J


def transmit(A, p):
    return fields(A.astype(float), p)[0]


def refine(A, p, flat):
    A = A.astype(float)
    for _ in range(8):
        z, J = fields(A, p)
        err = (flat / 4095.0 - z.sum(0)).ravel()
        step = np.linalg.solve(J.T @ J + np.eye(32) * 1e-8, J.T @ err)
        p = np.clip(p + step.reshape(2, -1).T, -0.2, 0.2)
        if np.max(abs(step)) < 1e-10:
            break
    if np.max(abs(err)) > 0.002:
        return None
    # Meet every quantization interval. Solve for a correction to all
    # shifts using the most constrained pixels, adding violations in batches.
    for _ in range(6):
        z, J = fields(A, p)
        diff = (4095 * z.sum(0) - flat).ravel()
        if np.max(abs(diff)) < 0.5:
            return p
        idx = abs(diff) > 0.44
        M = np.vstack([J[idx], -J[idx]])
        c = np.r_[diff[idx], -diff[idx]]
        sol = linprog(
            np.r_[np.zeros(32), 1.0],
            np.column_stack([M, -np.ones(len(c))]),
            -c,
            bounds=list(zip(4095 * (-0.2 - p.T.ravel()), 4095 * (0.2 - p.T.ravel())))
            + [(0, None)],
            method="highs",
        )
        if not sol.success:
            return None
        p = p + sol.x[:-1].reshape(2, -1).T / 4095
    return None


def estimate(flat, maxstarts=160):
    a = flat.astype(float) / 4095.0
    n = len(a)
    b = np.fft.fftfreq(n)
    mean = 0.9 + 0.1 * np.cos(2 * np.pi * b)
    spec = np.fft.fft2(a) / (mean[:, None] * mean)
    ac = np.fft.ifft2(abs(spec) ** 2).real
    ac -= ac.mean()
    ac[0, 0] = -1e6
    seeds = np.stack(
        np.unravel_index(ac.ravel().argsort()[::-1][:maxstarts], a.shape), 1
    )

    # A weak true difference can rank below a false autocorrelation peak.
    # Explore one-site exchanges and reject supports whose deconvolution
    # is far from binary. Quotient out translation before repeating work.
    def neighbors(points, conf):
        yield points
        # The residual of a nearly correct mask reveals a missing repeat.
        kernel = np.zeros_like(a)
        kernel[tuple(np.array(points).T)] = 1
        H = np.fft.fft2(kernel)
        pattern = np.fft.ifft2(spec * H.conj() / (abs(H) ** 2 + 1)).real > 0.5
        P = np.fft.fft2(pattern)
        corr = np.fft.ifft2((spec - H * P) * P.conj()).real
        low = sorted(range(16), key=lambda k: corr[points[k]])[:4]
        for index in np.argpartition(-corr.ravel(), 4)[:4]:
            pos = divmod(int(index), n)
            if pos not in points:
                for k in low:
                    yield points[:k] + [pos] + points[k + 1 :]
        for k, p in enumerate(points):
            score = conf - np.roll(ac, p, (0, 1))
            for v in np.argpartition(-score.ravel(), 5)[:5]:
                target = divmod(int(v), n)
                if target != p:
                    yield points[:k] + [target] + points[k + 1 :]

    def origin(points):
        return min(
            tuple(sorted(((i - x) % n, (j - y) % n) for i, j in points))
            for x, y in points
        )

    seen = set()
    for i, j in seeds:
        scores = ac + np.roll(ac, (i, j), (0, 1))
        for loc in scores.ravel().argsort()[:-23:-1]:
            conf = scores.copy()
            points = [(0, 0), (i, j)]
            for _ in range(14):
                target = divmod(int(loc), n)
                points.append(target)
                conf += np.roll(ac, target, (0, 1))
                loc = conf.argmax()
            # Resolve weak peaks by coordinate ascent on pairwise support.
            for _ in range(3):
                changed = False
                for k, old in enumerate(points):
                    conf -= np.roll(ac, old, (0, 1))
                    target = divmod(int(conf.argmax()), n)
                    changed |= target != old
                    points[k] = target
                    conf += np.roll(ac, target, (0, 1))
                if not changed:
                    break
            sig = origin(points)
            if sig in seen:
                continue
            seen.add(sig)
            for idx, points in enumerate(neighbors(points, conf)):
                kernel = np.zeros_like(a)
                kernel[tuple(np.array(points).T)] = 1
                H = np.fft.fft2(kernel)
                est = np.fft.ifft2(spec * H.conj() / (abs(H) ** 2 + 1.0)).real
                binary = (est > 0.5).astype(float)
                metric = np.mean((est - binary) ** 2)
                if metric > 0.11 and idx == 0:
                    break
                if metric > 0.049:
                    continue
                for _ in range(5):
                    A = np.array([np.roll(binary, p, (0, 1)) for p in points])
                    p = polish(A, a)
                    p = np.clip(p, -0.2, 0.2)
                    kernel = np.zeros_like(a)
                    for (i0, j0), (x, y) in zip(points, p):
                        i1, j1 = (i0 + int(np.sign(y))) % n, (j0 + int(np.sign(x))) % n
                        x, y = abs(x), abs(y)
                        kernel[i0, j0] += (1 - x) * (1 - y)
                        kernel[i1, j0] += y * (1 - x)
                        kernel[i0, j1] += x * (1 - y)
                        kernel[i1, j1] += x * y
                    H = np.fft.fft2(kernel)
                    r = np.fft.ifft2(
                        np.fft.fft2(a) * H.conj() / (abs(H) ** 2 + 0.025)
                    ).real
                    if np.array_equal(binary, r > 0.5):
                        # Neighbor stencils can overlap. Recheck quadrants
                        # near a cell boundary before trying wider restarts.
                        guess = p.copy()
                        p = refine(A, guess, flat)
                        if p is None:
                            for j in np.argsort(abs(guess.ravel()))[:8]:
                                alternative = guess.copy()
                                alternative.flat[j] *= -1
                                p = refine(A, alternative, flat)
                                if p is not None:
                                    break
                        if p is None:
                            trial = np.random.default_rng(917)
                            for _ in range(8):
                                p = refine(A, trial.uniform(-0.18, 0.18, (16, 2)), flat)
                                if p is not None:
                                    break
                        if p is not None:
                            order = sorted(
                                range(16),
                                key=lambda i: np.packbits(A[i].astype("u1")).tobytes(),
                            )
                            return A[order], p[order]
                        break
                    binary = (r > 0.5).astype(float)
    raise ValueError("Unable to reproduce the photometric calibration")
