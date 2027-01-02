"""Identify the rig, separate the modal powers and fit the recorded drives."""

import sys
import json
from pathlib import Path
import numpy as np
import av
from scipy.linalg import eigh, solve as pos
from scipy.optimize import minimize

from scipy.io import wavfile
from PIL import Image


SIDE = 83
COUNTS = 2**24


def recover_shutters(flat):
    import register

    gates, offset = register.estimate(flat)
    return register.transmit(gates, offset)


N = 192
S = np.sin(np.pi * np.outer((np.arange(N) + 0.5) / N, np.arange(1, 13)))
V, U = np.mgrid[1:13, 1:13].reshape(2, -1)
T = np.arange(48) / 240
X, Y = np.meshgrid([0.17, 0.38, 0.59, 0.80], [0.19, 0.48, 0.77])
SHAPE = np.sin(np.pi * np.outer(U, X.ravel())) * np.sin(np.pi * np.outer(V, Y.ravel()))


def read(root):
    rate, pc = wavfile.read(root / "bank.wav")
    assert rate == 8000
    with av.open(str(root / "decay.avi")) as f:
        img = np.stack([a.to_ndarray(format="gray") for a in f.decode(video=0)])
    return img.reshape(12, 48, N, N), pc.reshape(32, 1600).astype(float) / 32768


grid = np.sin(np.pi * np.outer(np.arange(1, 13), np.arange(1, 13)) / 13)
P = np.kron(grid, grid) / 6.5
base = np.diag((np.pi * np.hypot(U / 0.5, V / 0.37)) ** 2)
unit = (2 * np.pi * 60) ** 2


def project(x):
    return ((S.T @ x @ S) * (2 / N) ** 2).reshape(len(x), -1).T


# Defocus and tilt span smooth fields nearly collinear with the low
# membrane modes. Work in the orthogonal complement of the sine basis.
Y0, X0 = (np.indices((N, N)) + 0.5) / N - 0.5
F0 = np.stack([X0, Y0, X0**2 + Y0**2])
B0 = np.concatenate([np.ones((1, N, N)), F0])
R0 = B0 - S @ project(B0).T.reshape(-1, 12, 12) @ S.T
Q0 = np.linalg.qr(R0.reshape(4, -1).T, mode="reduced")[0].T * N


def carrier(y, rank):
    from scipy.fft import fft2

    # Search a bank of quadratic phase screens. A real pair product
    # gives both signs, so only nonnegative curvature need be scanned.
    size = 256
    scale = N / size
    freq = np.arange(-60, 61)
    templates = np.exp(
        (-2j * np.pi * np.arange(0, 7, 2)[:, None, None]) * F0[2]
    ).astype("complex64")

    def peaks(product):
        z = fft2(templates * product.astype("f"), s=(size, size))
        s = abs(z[:, freq[:, None], freq])
        s[0, :60] = 0
        s[0, 60, :60] = 0
        out = []
        for _ in range(7):
            k, i, j = np.unravel_index(s.argmax(), s.shape)
            out.append([scale * freq[j], scale * freq[i], 2 * k])
            s[max(k - 1, 0) : k + 2, max(i - 1, 0) : i + 2, max(j - 1, 0) : j + 2] = 0
        out = np.array(out)
        return np.vstack([out, -out])

    a = np.stack([peaks(v * y[-1]) for v in y[:-1]])
    # Choose a common tap via approximate closure of frequency triangles.
    refs = []
    partners = []
    for j in range(len(a) - 1, len(a) - 5, -1):
        other = np.stack([peaks(v * y[j]) for v in y[:-1]])
        partners.append(other)
        delta = (
            a[:, :, None, None] - a[j, None, None, :, None] - other[:, None, None, :, :]
        )
        match = np.sum((delta / np.array([0.75, 0.75, 2])) ** 2, axis=-1).min(axis=-1)
        refs.append(np.exp(-match))
    scores = np.stack(refs)
    seed = np.argsort(-scores[0].max(1).sum(0)[:7])[rank]
    ix = scores[0, :, :, seed].argmax(1)
    for _ in range(3):
        votes = sum(mat[:, :, k] for mat, k in zip(scores, ix[::-1]))
        ix = votes.argmax(1)
    fit = a[np.arange(len(a)), ix]
    # Pool noisy sub-bin estimates along paths through the other anchors.
    for _ in range(3):
        votes = [a]
        for j, obs in enumerate(partners):
            votes.append(obs + fit[-j - 1])
        fields = np.concatenate(votes, axis=1)
        dist = ((fields - fit[:, None]) / [0.75, 0.75, 2]) ** 2
        weights = np.exp(-0.6 * dist.sum(-1))
        fit = np.sum(fields * weights[:, :, None], axis=1) / weights.sum(
            1, keepdims=True
        )
    u = 2 * np.pi * np.vstack([fit, np.zeros(3)]) @ F0.reshape(3, -1)
    waves = y.reshape(len(y), -1) * np.exp(-1j * u)
    phases = np.angle(np.linalg.eigh(waves @ waves.T.conj())[1][:, -1])
    return (u + phases[:, None]).reshape(y.shape)


def extract(img, rank):
    y = (img.astype(float) - 128) / 100.0
    c = carrier(y, rank)
    # First refine the coherent component without allowing local phase wraps.
    center = B0.reshape(4, -1).copy()
    center[1:] -= center[1:].mean(1, keepdims=True)
    center /= np.sqrt(np.mean(center**2, 1, keepdims=True))

    def coherence(p):
        angle = (p.reshape(-1, 4) @ center).reshape(y.shape) + c
        cos = y * np.cos(angle)
        sin = y * np.sin(angle)
        u, v = cos.mean(0), sin.mean(0)
        return -0.5 * len(y) * (u * u + v * v).sum(), (
            (u * sin - v * cos).reshape(len(y), -1) @ center.T
        ).ravel()

    start = minimize(
        coherence,
        np.zeros(len(y) * 4),
        jac=True,
        method="L-BFGS-B",
        options=dict(maxiter=12),
    )
    c = c + (start.x.reshape(-1, 4) @ center).reshape(y.shape)
    co = np.cos(c)
    si = np.sin(c)

    def parts(p):
        p = p.reshape(len(y), 148)
        v = S @ p[:, :144].reshape(-1, 12, 12) @ S.T
        z = v + (p[:, 144:] @ Q0).reshape(y.shape)
        C = np.cos(z)
        Z = np.sin(z)
        h = co * C - si * Z
        s = si * C + co * Z
        hh = (h * h).sum(0)
        hs = (h * s).sum(0)
        ss = (s * s).sum(0)
        yh = (y * h).sum(0)
        ys = (y * s).sum(0)
        det = np.maximum(hh * ss - hs**2, 1e-9)
        a = (yh * ss - hs * ys) / det
        b = (ys * hh - hs * yh) / det
        return a * h + b * s - y, b * h - a * s, z

    def fun(p):
        diff, jac, _ = parts(p)
        loss = (diff**2).mean(0)
        if fixed is None:
            cost = threshold**2 * np.log1p(loss / threshold**2)
            w = 1 / (1 + loss / threshold**2)
        else:
            cost = loss * fixed
            w = fixed
        g = w * diff * jac
        result = np.column_stack(
            ((S.T @ g @ S).reshape(len(y), 144), g.reshape(len(y), -1) @ Q0.T)
        )
        return 0.5 * len(y) * cost.sum(), result.ravel()

    p = np.zeros((len(y), 148)).ravel()
    fixed = None
    for threshold in (0.25, 0.05, 0.012, 0.0):
        if not threshold:
            fixed = (parts(p)[0] ** 2).mean(0) < 0.022**2
            if not fixed.any():
                return np.zeros_like(y), np.inf, c
        opt = minimize(fun, p, jac=True, method="L-BFGS-B", options=dict(maxiter=20))
        p = opt.x
    diff, _, z = parts(p)
    z = z - z.mean(0)
    q = (
        np.linalg.lstsq(
            R0.reshape(4, -1).T,
            (z - S @ project(z).T.reshape(-1, 12, 12) @ S.T).reshape(len(y), -1).T,
            rcond=None,
        )[0].T
        @ B0.reshape(4, -1)
    ).reshape(y.shape)
    return (
        z - q,
        np.sqrt((diff[:, fixed] ** 2).mean()),
        c + q,
    )


def eig(c, m, k):
    M = np.eye(144) + 0.012 * P.T @ (m[:, None] * P)
    K = c * c * base + unit * P.T @ (k[:, None] * P)
    L, W = eigh(K, M)
    return L, W, W.T @ M


def profile(freq, t, X):
    z = np.exp((-12 + 1j * freq[:, None]) * t)
    mat = np.stack((z.real, z.imag, np.ones_like(z.real)), 2)
    mt = mat.transpose(0, 2, 1)
    inv = np.linalg.solve(mt @ mat, mt)
    P = np.eye(len(t)) - mat @ inv
    coef = (inv @ X[:, :, None])[:, :, 0]
    val = (mat @ coef[:, :, None])[:, :, 0]
    rate = coef[:, 1, None] * z.real - coef[:, 0, None] * z.imag
    return X - val, P, val - coef[:, 2, None], rate, coef[:, 2, None]


def initial(b):
    n = b.shape[1]
    t = T[-n:]
    base2 = np.diag(base)
    low = np.argsort(base2)[:20]
    x = b[low]

    # Variable projection against the low bare orders, allowing a
    # shared displacement of every observation time except the anchor.
    def fit(c):
        g = np.sqrt((c * c * base2[low] + 3.5 * unit) / 1.042 - 144)

        def fun(offset):
            tau = t + np.r_[offset, 0] * 1e-5
            err, P, f, r, _ = profile(g, tau, x)
            w = 1 / (1 + (g / 5400) ** 4)
            grad = (w[:, None] * err * (12 * f - g[:, None] * r)).sum(0)
            return 0.5 * np.sum(w[:, None] * err**2), grad[:-1] * 1e-5

        opt = minimize(
            fun,
            np.zeros(n - 1),
            jac=True,
            bounds=[(-45, 45)] * (n - 1),
            method="L-BFGS-B",
            options=dict(maxiter=50, ftol=1e-11, gtol=1e-9),
        )
        return opt.fun, c, np.r_[opt.x, 0]

    return sorted([fit(c) for c in range(85, 126)], key=lambda a: a[0])


def refine(b, c, dt, stats=None):
    n = len(dt)
    # A free phase can put one exposure a cycle away. Rescan each
    # clock reading against the predicted low-order trajectory.
    low = np.argsort(np.diag(base))[:20]
    g = np.sqrt((c * c * np.diag(base)[low] + 3.5 * unit) / 1.042 - 144)
    grid = np.arange(-45, 46)
    for _ in range(2):
        _, _, f, r, offset = profile(g, T[-n:] + dt * 1.0e-5, b[low])
        z = np.exp((-12 + 1j * g[:, None, None]) * (grid - dt[:, None])[None] * 1.0e-5)
        pred = offset[:, :, None] + z.real * f[:, :, None] + z.imag * r[:, :, None]
        dt[:-1] = grid[np.argmin(((b[low, :, None] - pred) ** 2).sum(0), axis=1)[:-1]]
    m = np.full(144, 3.5)
    k = m.copy()

    def inventory(x):
        return (np.argsort(np.argsort(x)) // 18).astype(float)

    for j in range(15):
        L, W, B = eig(c, m, k)
        freq = np.sqrt(L - 144.0)
        t = T[-n:] + dt * 1.0e-5
        x = B @ b
        d, Proj, p, r, _ = profile(freq, t, x)
        # Derivative of the eigenvectors and of the oscillator phase.
        lam = L[:, None] - L[None, :]
        np.fill_diagonal(lam, 1)
        V = W.T @ P.T
        H = (Proj @ p.T).transpose(0, 2, 1) / lam[:, :, None]
        ids = np.arange(144)
        H[ids, ids] = -(Proj @ (r * t)[:, :, None])[:, :, 0] / (2 * freq[:, None])

        def deriv(w):
            return (
                V.T[:, None, :]
                @ (H * w[None, :, None])
                .reshape(144, 144, n)
                .transpose(1, 0, 2)
                .reshape(144, -1)
            ).reshape(144, 144, n) * V.T[:, :, None]

        slope = (12 * p - r * freq[:, None]) * 1e-5
        J = np.concatenate(
            (
                deriv(-0.012 * L),
                deriv(np.ones_like(L) * unit),
                (Proj * slope[:, None, :]).transpose(2, 0, 1)[:-1],
            )
        ).reshape(288 + n - 1, -1)
        if j == 7 and stats is not None:
            spectrum = np.linalg.svd(J, compute_uv=False)
            stats.update(
                condition=float(spectrum[0] / spectrum[-1]),
                smallest_singular_value=float(spectrum[-1]),
            )
        if j >= 8:
            J[:144] = 0
        if j >= 10:
            J[288:] = 0
        step = pos(
            J @ J.T + np.eye(len(J)) * (2.0e-6 if j < 3 else 1.0e-9),
            -J @ d.ravel(),
            assume_a="pos",
        )
        m = np.clip(m + step[:144], 0, 7)
        k = np.clip(k + step[144:288], 0, 7)
        dt[:-1] = np.clip(dt[:-1] + step[288:], -45, 45)
        if j == 7:
            m = inventory(m)
        if j == 9:
            dt = np.round(dt)
    return c, inventory(m), inventory(k), dt, np.linalg.norm(d)


def atoms(s, shapes, bank):
    # For a held sample the two endpoint kicks give a single complex factor.
    end = np.exp(s[:, None] * (0.208 - np.arange(1600) / 8000))
    moment = (end @ bank.T) * (-np.expm1(-s / 8000) * 770 / s.imag)[:, None]
    delays = np.exp(-s[:, None] * np.arange(16) * 0.0005)
    q = shapes[:, :, None, None] * moment[:, None, :, None] * delays[:, None, None, :]
    return np.stack((q.imag, q.real), axis=1).reshape(288, -1)


def fit_window(u, err, beam, stats=None):
    b = project(u)
    if stats is not None:
        stats["carrier"] = beam
    candidates = initial(b)
    solutions = []
    for _, speed, offset in candidates[:3]:
        diagnostics = {} if stats is not None else None
        c, m, k, delay, res = refine(b, speed, offset, diagnostics)
        solutions.append((res, c, m, k, delay, diagnostics))
        if res < 0.04:
            break
    res, c, m, k, delay, diagnostics = min(solutions, key=lambda row: row[0])
    if stats is not None:
        stats.update(
            **diagnostics,
            speed=int(c),
            timing=delay.astype(int).tolist(),
            residual=float(res),
        )
    return c, m, k, delay, err, b


def calibrate(img, count=20, stats=None):
    # The four shutter taps give independent views. Rerank the initial
    # triangle hypotheses if no clock and mechanical fit supports one.
    opts = []
    for rank in range(6):
        u, err, beam = extract(img[-count:], rank)
        # Shot noise plus rounding gives about 0.58 gray levels before
        # the per-pixel nuisance fit. Large errors indicate phase slips.
        if rank < 5 and (not np.isfinite(err) or err > 0.0065):
            continue
        if not np.isfinite(err):
            continue
        info = {"anchor_rank": rank + 1}
        solution = fit_window(u, err, beam, info)
        cost = info["residual"] / np.sqrt(count)
        opts.append((cost, solution, info))
        if cost < 0.009:
            break
    if not opts:
        raise ValueError("No consistent fringe trajectory")
    _, best, diagnostics = min(opts, key=lambda row: row[0])
    if stats is not None:
        stats.update(diagnostics)
    return best


def correct(obs, H, D, pred, exhaustive=False):
    u = pred.copy()
    w = 1 / np.maximum(obs.mean(0), np.median(obs.mean(0)) * 0.02)

    def z(k):
        return D[:, u[2 * k]] + D[:, u[2 * k + 1]]

    F = H @ np.stack([z(i) for i in range(12)])
    for step in range(1 if exhaustive else 7):
        before = u.copy()
        for k in range(12):
            h = H[:, k, None]
            F -= h * z(k)
            ticks = np.arange(16)
            a, b = u[2 * k : 2 * k + 2]
            ii = (a // 16) * 16 + ticks.repeat(16)
            jj = (b // 16) * 16 + np.tile(ticks, 16)
            if exhaustive:
                # Conditional on the other sites, score every legal
                # two-record replacement and tick pair jointly.
                used = np.delete(u, np.s_[2 * k : 2 * k + 2]) // 16 % 32
                available = np.setdiff1d(np.arange(32), used)
                left, right = np.triu_indices(len(available), 1)
                ii = (
                    512 * k
                    + 16 * available[left].repeat(256)
                    + np.tile(ticks.repeat(16), len(left))
                )
                jj = (
                    512 * k
                    + 16 * available[right].repeat(256)
                    + np.tile(ticks, len(right) * 16)
                )
            elif step >= 2:
                # Allow replacing either atom while keeping the other.
                pool = k * 512 + np.arange(512)
                ii = np.r_[ii, pool, np.full(512, a)]
                jj = np.r_[jj, np.full(512, b), pool]
            ab = D[:, ii] + D[:, jj]
            # Weighted squared residual using calibrated power. Use
            # all masks jointly and update a pair as one block.
            p = abs(ab) ** 2 * w[:, None]
            y = (obs - abs(F) ** 2) * w
            d = ab * np.sqrt(w[:, None])
            c = h * F * np.sqrt(w)
            score = len(H) * (p * p).sum(0) - 2 * y.sum(0) @ p
            score += 4 * np.real(c.conj().sum(0) @ (p * d) - (y * c.conj()).sum(0) @ d)
            score += 2 * np.real(
                (c.conj() ** 2).sum(0) @ (d * d) + (abs(c) ** 2).sum(0) @ p
            )
            idx = score.argmin()
            u[2 * k : 2 * k + 2] = ii[idx], jj[idx]
            F += h * z(k)
        if step >= 2 and list(before) == list(u):
            break
    return u


def unpack(ids):
    ans = [[] for _ in range(12)]
    for i in ids.tolist():
        site, j = divmod(i, 512)
        ans[site].append([j // 16 + 1, j % 16])
    return ans


def power_dictionary(c, m, k, bank):
    L, W, _ = eig(c, m, k)
    s = -12 + 1j * np.sqrt(L - 144)
    mat = atoms(s, W.T @ SHAPE, bank).reshape(144, 2, -1)
    D = mat[:, 1] + 1j * mat[:, 0]
    small = np.sin(np.pi * np.outer((np.arange(SIDE) + 0.5) / SIDE, np.arange(1, 13)))
    spatial = (np.kron(small, small) @ W) ** 2
    return D, spatial, L


def center(x):
    x = x - x.mean(1, keepdims=True)
    return x / np.maximum(np.linalg.norm(x, axis=1, keepdims=True), 1.0e-9)


def partitions():
    return 1.0 - 2.0 * (np.arange(2048)[:, None] >> np.arange(11, -1, -1) & 1)


def transport(shutters, spatial):
    return (
        shutters.reshape(16, -1, 1).transpose(1, 0, 2) * spatial[:, None, :]
    ).reshape(SIDE**2, -1)


def integrate(fields, spatial, L, shutters):
    energy = (abs(fields) ** 2 * (L / 1.0e8)) @ spatial.T
    return COUNTS * (energy * shutters.reshape(16, -1)).sum(0)


def observations(image, c, m, k, bank, shutters):
    D, spatial, L = power_dictionary(c, m, k, bank)
    raw = image.ravel().astype(float) / COUNTS
    # Fit all 16 repeats at once in the calibrated squared-mode basis.
    matrix = transport(shutters, spatial)
    power = pos(matrix.T @ matrix, matrix.T @ raw, assume_a="pos").reshape(16, 144)
    shapes = eig(c, m, k)[1].T @ SHAPE
    return D, spatial, L, np.maximum(0, power) * 1.0e8 / L, shapes


def relative(obs, stats=None):
    # Two switch rows divide the drivers into those whose relative
    # polarity changes and those whose polarity stays the same.
    # The absolute power contrast vanishes when either group is silent.
    A = partitions()
    Y = np.hstack([o[3] for o in obs])
    V = np.vstack([o[4] for o in obs]) ** 2
    V /= V.sum(1, keepdims=True)
    X = Y / np.maximum(Y.mean(0), 1.0e-15)
    i, j = np.triu_indices(len(X), 1)
    templates = np.sqrt(np.maximum(1 - (A @ V.T) ** 2, 0))
    score = center(np.sqrt(abs(X[i] - X[j]))) @ center(templates).T
    scores = np.zeros((len(X), len(X), len(A)))
    scores[i, j] = scores[j, i] = score
    # Combine two-edge paths using the group law on relative signs.
    edges = scores.argmax(2)
    paths = edges[:, :, None] ^ edges[None, :, :]
    consensus = []
    for votes in paths:
        ids = np.array([np.bincount(col).argmax() for col in votes.T])
        consensus.append(ids ^ ids[0])
    ids = np.array([np.bincount(col).argmax() for col in np.array(consensus).T])
    for _ in range(4):
        index = ids[:, None] ^ np.arange(len(A))
        mean = np.array([s[np.arange(len(X))[:, None], index].mean(0) for s in scores])
        ids = mean.argmax(1)
        ids = ids ^ ids[0]
    if stats is not None:
        stats.update(
            edges=edges[i, j].tolist(),
            contrast_margin=float(np.diff(np.sort(mean)[:, -2:]).min()),
        )
    return A[ids]


def radial(H, power, shapes, rng, repeats=48):
    # A single mode has more free parameters than observations.
    # Use the driver-to-mode coupling as a prior on complex amplitudes.
    a = np.sqrt(np.maximum(power.T, 0))
    scale = np.maximum(np.linalg.norm(a, axis=1, keepdims=True), 1.0e-15)
    amp = a / scale
    z = amp[:, :, None] * np.exp(2j * np.pi * rng.random((144, len(H), repeats)))
    C = shapes**2
    C /= C.mean(1, keepdims=True)
    ht = C[:, :, None] * H.T
    G = H @ ht
    for alpha, count in [(1.0, 30), (0.12, 30), (0.02, 20), (0.003, 30)]:
        inv = ht @ np.linalg.inv(G + np.eye(len(H)) * alpha)
        F = H @ inv
        for _ in range(count):
            y = F @ z
            z = y * (amp[:, :, None] / np.maximum(abs(y), 1e-15))
    x = inv @ z
    cost = (abs((H @ x) - z) ** 2).sum(1) / alpha + (
        abs(x) ** 2 / (C[:, :, None] + 1.0e-10)
    ).sum(1)
    return x[np.arange(len(x)), :, cost.argmin(1)] * scale


def shortlist(D, q, power):
    # Rank relative-delay hypotheses, profiling out a common time
    # offset later using the interference between different drivers.
    ranks = []
    i, j = np.triu_indices(32, 1)
    u, v = np.repeat(i, 31), np.repeat(j, 31)
    delta = np.tile(np.arange(-15, 16), len(i))
    left = u * 16 + np.maximum(-delta, 0)
    right = v * 16 + np.maximum(delta, 0)
    w = 1 / np.maximum(np.sqrt(power.mean(0)), 1.0e-10)
    for k in range(12):
        x = D[:, k * 512 : (k + 1) * 512].T
        amp = abs(x[left] + x[right]) * w
        target = abs(q[:, k]) * w
        sc = ((amp - target) ** 2).sum(1)
        ix = sc.argsort()[:64]
        ranks.append(np.stack([512 * k + left[ix], 512 * k + right[ix]], 1))
    return np.array(ranks)


def align(h, D, power, q, rank, rng, reps=24, num=18):
    # Each mode's rotation and conjugation disappear from its real
    # Gram matrix. Fit the off-diagonal entries jointly over modes.
    w = 1.0 / np.maximum(power.mean(0), 1.0e-20)
    b = q * np.sqrt(w[:, None])
    G = (b[:, :, None] * b[:, None, :].conj()).real
    np.einsum("mii->mi", G)[:] = 0
    pp = []
    com = []
    for ls in rank[:, :num]:
        a = np.array([r + j for r in ls for j in range(16 - max(r % 16))])
        cand = (D[:, a[:, 0]] + D[:, a[:, 1]]).T * np.sqrt(w)
        pp.append(a)
        com.append(cand)
    alt = np.zeros((12, reps), int)
    fields = np.stack([v[rng.integers(0, min(len(v), 12), reps)] for v in com])
    sg = rng.choice([-1, 1], (12, reps))
    fields *= sg[:, :, None]
    for _ in range(6):
        for k in rng.permutation(12):
            fields[k] = 0
            v = com[k]
            r = np.einsum("mi,irm->rm", G[:, k], fields)
            d2 = (abs(fields) ** 2).sum(0)
            e2 = (fields**2).sum(0)
            # Minimize the sum over j of (G_jk-Re(c_j* z_k))^2.
            lin = 2 * np.real(r.conj() @ v.T)
            quad = (d2 @ abs(v.T) ** 2 + np.real(e2.conj() @ (v.T**2))) / 2
            idx = (abs(lin) - quad).argmax(1)
            alt[k] = idx
            sg[k] = np.where(lin[np.arange(reps), idx] < 0, -1, 1)
            fields[k] = v[idx] * sg[k, :, None]
    err = ((abs(np.einsum("jk,krm->rjm", h, fields)) ** 2 - power * w) ** 2).mean(
        (1, 2)
    )
    best = np.argmin(err)
    return np.concatenate([p[a[best]] for p, a in zip(pp, alt)]), sg[:, best], err.min()


def propose(H, obs, rng, budget=1):
    D, _, _, power, V = obs
    q = radial(H, power, V, rng, 48 * budget)
    rank = shortlist(D, q, power)
    return align(H, D, power, q, rank, rng, 24 * budget, 18 * budget)


def recover(maps, H, obs, prior, rng, stats, shutters):
    D, spatial, L, power, _ = obs
    # Weak absolute-time cues can leave the whole schedule shifted.
    # Try adjacent cyclic initializations, then re-fit legal tick pairs
    # in the original non-periodic experiment. Test against raw counts.
    best = np.inf
    calls = 0
    restart = None
    for budget in range(1, 5):
        pred, _, err = prior if budget == 1 else propose(H, obs, rng, budget)
        # Re-estimate the common onset offset after pair updates. A
        # coherent but shifted solution can miss entire key attacks near
        # the edges of the playback interval.
        queue = [(pred, False)]
        if restart is not None:
            queue.insert(0, (restart, True))
        for pred, refit in queue:
            for lag in sorted(range(-7, 9), key=abs):
                start = pred // 16 * 16 + (pred % 16 + lag) % 16
                ids = np.sort(correct(power, H, D, start))
                if refit and abs(lag) <= 2:
                    joint = correct(power, H, D, ids, exhaustive=True)
                    ids = np.sort(correct(power, H, D, joint))
                drives = D[:, ids].reshape(144, 12, 2).sum(2).T
                estimate = integrate(H @ drives, spatial, L, shutters)
                diff = estimate - maps.ravel()
                loss = float(np.sqrt(np.mean(diff**2)))
                calls += 1
                if loss < best:
                    best = loss
                    result = unpack(ids)
                    restart = ids
                    stats.update(
                        starts=budget,
                        refit=refit,
                        map_rmse=loss,
                        map_condition=float(np.linalg.cond(spatial)),
                        prefit=np.sort(pred).tolist(),
                        initial_power_mse=float(err),
                        lag=lag,
                    )
                # A correct model has unit mean normalized squared error under
                # photon counting. This is a search stop, not a grading tolerance.
                if np.mean(diff**2 / (1 / 12 + estimate / 64)) < 1.25:
                    stats.update(searches=calls)
                    return result
        stats.update(searches=calls)
    return result


def infer(capture, rigs, bank, seed=284, stats=None):
    flat, maps = capture
    shutters = recover_shutters(flat)
    rng = np.random.default_rng(seed)
    obs = [observations(f, *rig, bank, shutters) for f, rig in zip(maps, rigs)]
    H = relative(obs, stats)
    prior = [propose(H, o, rng) for o in obs]
    # Each installation estimates column signs up to a global sign.
    votes = np.array([s for _, s, _ in prior])
    vector = np.linalg.eigh(votes.T @ votes)[1][:, -1]
    H = H * np.where(vector < 0, -1, 1)
    rows = [{} for _ in rigs]
    runs = [
        recover(f, H, o, p, rng, row, shutters)
        for f, o, p, row in zip(maps, obs, prior, rows)
    ]
    if stats is not None:
        stats.update(trials=rows, masks=H.tolist())
    return runs


def scans(root):
    tiles = np.array(Image.open(root / "power.png"), dtype=np.int64).reshape(
        25, SIDE, SIDE
    )
    return tiles[0], tiles[1::2] + 65536 * tiles[2::2]


def solve(root):
    imgs, bank = read(root)
    rigs = [calibrate(img)[:3] for img in imgs]
    return dict(runs=infer(scans(root), rigs, bank))


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    root = Path(sys.argv[1])
    (root / "answer.json").write_text(json.dumps(solve(root)) + "\n")
