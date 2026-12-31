"""Estimate a directed roller cycle and invert the cyclic tension mixture."""

import numpy as np
from scipy.optimize import minimize_scalar


def _cycle(y):
    # Two neighbours share 16 of their 20 inputs. With independent fair
    # signs the expected squared difference at separations 1,2,... is
    # 8,16,24,32,40,... . Cap at the largest possible adjacent difference.
    n = y.shape[1]
    distance = np.mean(np.minimum((y[:, :, None] - y[:, None, :]) ** 2, 64), 0)
    left, right = np.triu_indices(n, 1)
    edges = np.zeros((n, n), bool)
    degree = np.zeros(n, int)
    component = np.arange(n)
    for k in np.argsort(distance[left, right]):
        i, j = left[k], right[k]
        if degree[i] == 2 or degree[j] == 2:
            continue
        if component[i] == component[j] and degree.sum() < 2 * (n - 1):
            continue
        component[component == component[j]] = component[i]
        edges[i, j] = edges[j, i] = True
        degree[[i, j]] += 1
    cycle = [0]
    for _ in range(n - 1):
        i, j = np.flatnonzero(edges[cycle[-1]])
        cycle.append(j if len(cycle) > 1 and i == cycle[-2] else i)

    # A positive gap certifies that each vertex uses its two nearest
    # neighbours, hence this undirected cycle alone minimizes edge cost.
    outside = np.where(edges | np.eye(n, dtype=bool), np.inf, distance)
    gap = (outside.min(1) - (distance * edges).max(1)).min()
    # One-course delay differences are 1,3,5. Overlap with the preceding
    # course peaks at a displacement of +3, breaking the reflection.
    z = y[:, cycle]
    score = np.mean(z * (np.roll(z, (1, 3), (0, 1)) - np.roll(z, (1, -3), (0, 1))))
    if score < 0:
        cycle = cycle[:1] + cycle[:0:-1]
    return np.asarray(cycle), float(gap), float(abs(score))


def _calibrate(y, weight):
    # All noiseless tensions are even. Estimate a small common gain error
    # by locating the spectral peak near one cycle per two tension units.
    def peak(q):
        return np.mean(weight * np.exp(1j * np.pi * q * y))

    grid = np.linspace(0.75, 1.4, 27)
    q = max(grid, key=lambda v: abs(peak(v)))
    q = minimize_scalar(
        lambda v: -abs(peak(v)), bounds=(q - 0.025, q + 0.025), method="bounded"
    ).x
    return y * q - np.angle(peak(q)) / np.pi


def _solve(y, w, f, robust=False):
    """Box-constrained deconvolution via projection onto the graph of A.

    For binary x, s=A x has even entries. Linearly interpolate the weighted
    loss between even knots so its convex relaxation keeps all binary costs
    exactly. Use absolute error on the first pass and half squared error on
    the final pass. ADMM updates use a 2-D FFT and scalar proximal maps.
    """
    denom = 1 + abs(f) ** 2
    x = np.zeros_like(y)
    s = 2 * np.rint(y / 2)
    u = np.zeros_like(y)
    v = np.zeros_like(y)
    tau = 0.5 * w
    for it in range(100 if robust else 250):
        # Orthogonal projection of (x-v, s-u) onto (b, A b).
        b = (np.fft.fft2(x - v) + f.conj() * np.fft.fft2(s - u)) / denom
        v += 1.7 * np.fft.ifft2(b).real - 0.7 * x
        u += 1.7 * np.fft.ifft2(f * b).real - 0.7 * s
        x = np.clip(v, -1, 1)
        v -= x
        # At an even knot k the subgradient interval of interpolated
        # half squared error is [k-y-1,k-y+1]. For absolute error clip
        # that same interval to [-1,1].
        k = 2 * np.rint((u + tau * y) / (2 * (1 + tau)))
        dual = np.clip(u - k, tau * (k - y - 1), tau * (k - y + 1))
        if robust:
            dual = np.clip(dual, -tau, tau)
        s, u = u - dual, dual
        if it % 10 != 9:
            continue
        cmd = np.where(x > 0, 1, -1)
        if robust:
            if np.min(abs(x)) > 0.95:
                break
        else:
            # Check the rounded candidate directly. For p in the exact
            # subgradient interval, every other feasible b increases the
            # loss by at least margin * ||b-cmd||_1 by convexity.
            r = _forward(cmd, f) - y
            p = np.clip(2 * u, w * (r - 1), w * (r + 1))
            margin = (-cmd * np.fft.ifft2(f.conj() * np.fft.fft2(p)).real).min()
            if margin > 1.0e-6:
                return cmd, float(margin)
    return cmd, None if robust else float(margin)


def _forward(x, f):
    return np.rint(np.fft.ifft2(f * np.fft.fft2(x)).real)


def infer(tension, gram=None, *, diagnostics=None):
    """Return binary commands in entry order and the directed 0-based cycle.

    Optional gram is proportional to observation precision. A positive
    diagnostics['dual_margin'] proves uniqueness for this cycle, fitted
    gain, offset, and final weights. The order test is separate.
    """
    y = np.asarray(tension, float)
    w = np.ones_like(y) if gram is None else np.asarray(gram, float)
    if y.shape != (172, 32) or y.shape != w.shape:
        raise ValueError("expected 172 courses by 32 entry tows")
    if not (np.isfinite(y).all() and np.isfinite(w).all() and np.all(w > 0)):
        raise ValueError("expected finite observations and positive precisions")
    w = w / np.median(w)
    order, edge_gap, orientation_gap = _cycle(y)
    y, w = y[:, order], w[:, order]
    kernel = np.zeros_like(y)
    for lag, delay in enumerate((0, 1, 4, 9)):
        kernel[lag, delay + np.arange(-2, 3)] = 1
    f = np.fft.fft2(kernel)

    initial = _calibrate(y, w)
    cmd, _ = _solve(initial, np.sqrt(w), f, robust=True)
    # Regress the observed signal on a tentative discrete reconstruction.
    # Standardized residuals flag gross outliers in the optical fit.
    for _ in range(3):
        fit = _forward(cmd, f)
        error = np.sqrt(w) * (initial - fit)
        scale = np.median(abs(error)) / 0.67449
        # Cap each outlier's contribution to the weighted squared error.
        weights = (
            w * np.minimum(1, max(1.0, 4 * scale) / np.maximum(abs(error), 1.0)) ** 2
        )
        design = np.stack((fit.ravel(), np.ones(y.size)), 1)
        a = np.sqrt(weights.ravel())
        gain, bias = np.linalg.lstsq(a[:, None] * design, a * y.ravel(), rcond=None)[0]
        initial = (y - bias) / gain
        updated, margin = _solve(initial, weights, f)
        if np.array_equal(cmd, updated):
            break
        cmd = updated
    if diagnostics is not None:
        residual = initial - _forward(cmd, f)
        diagnostics.update(
            edge_gap=edge_gap,
            orientation_gap=orientation_gap,
            dual_margin=margin,
            gain=float(gain),
            bias=float(bias),
            residual_rms=float(np.sqrt(np.mean(residual**2))),
        )
    return cmd[:, np.argsort(order)], order


def program(observed, gram, diagnostics=None):
    from distributor import recover, restore

    ring, gap, _ = _cycle(observed)
    y = _calibrate(observed, gram / np.median(gram))
    order, offsets, loss = recover(y, ring, solver=_solve)

    def align(array):
        return restore(array[:, order], offsets)[:, np.argsort(order)]

    # A single erroneous rotary offset can contaminate the fit in neighboring
    # courses. Mask each suspect course and predict it from delayed paths.
    weights = gram / np.median(gram)
    kernel = np.zeros_like(observed)
    for h in range(4):
        kernel[h, h * h + np.arange(-2, 3)] = 1
    f = np.fft.fft2(kernel)

    def score(shifts):
        z = restore(y[:, order], shifts)
        a = restore(weights[:, order], shifts)
        signs, cycle = infer(align(observed), align(gram), diagnostics=diagnostics)
        assert np.array_equal(cycle, order)
        errors = (a * (z - _forward(signs[:, order], f)) ** 2).sum(axis=1)
        return errors, signs, z, a

    errors, signs, z, a = score(offsets)
    for _ in range(4):
        bad = np.flatnonzero(errors > 2.5 * np.median(errors))
        proposals = []
        for row in bad:
            ww = a.copy()
            ww[row] = 0
            candidate, _ = _solve(z, ww, f)
            expected = _forward(candidate, f)[row]
            pred = np.array([np.roll(z[row], k) for k in range(32)])
            delta = np.argmin(np.sum((pred - expected) ** 2, axis=1))
            if delta:
                proposals.append((int(row), int(delta)))
        for row, delta in proposals:
            old = offsets.copy()
            offsets[row] += delta
            offsets = (offsets - offsets[0]) % 32
            alt = score(offsets)
            if alt[0].sum() < errors.sum():
                errors, signs, z, a = alt
                break
            offsets = old
        else:
            break
    if diagnostics is not None:
        diagnostics.update(raw_edge_gap=gap, alignment_loss=loss)
    return signs, order, offsets
