"""Recover unrestricted row shifts and orientation given an undirected cycle."""

import numpy as np


def _filters(kernel, std, delay):
    n, m = kernel.shape
    spectrum = abs(np.fft.fft2(kernel)) ** 2 + std**2
    # Each spatial frequency has its own temporal covariance. Cholesky
    # makes the score of a prefix independent of the unseen future.
    cov = np.fft.ifft(spectrum, axis=0)
    a = np.arange(n)
    W = np.linalg.inv(np.linalg.cholesky(cov[(a[:, None] - a) % n].transpose(2, 0, 1)))
    # At row i, the Wiener estimate for the command in row j=i-delay
    # depends on the last delay+1 whitened rows. Compute its coefficients
    # and the posterior marginal variance using a Gaussian prior.
    f = np.fft.fft(kernel[:4], axis=1)
    P = np.zeros_like(W)
    for j in range(n - delay):
        sl = slice(j, j + delay + 1)
        P[:, sl, j] = np.einsum("mij,jm->mi", W[:, sl, j : j + 4], f)
    var = 1 - np.sum(abs(P) ** 2, axis=(0, 1)) / m
    return W, P.conj(), var


def _correction(mu, v):
    # Minus twice log posterior density at the two allowed signs,
    # with constants independent of the shifts removed.
    return ((abs(mu) - 1) ** 2 / v - 2 * np.log1p(np.exp(-2 * abs(mu) / v))).sum(-1)


def _beam(t, filters, beam=64, delay=4, weight=1.25):
    n, m = t.shape
    W, P, var = filters
    bases = np.exp(-2j * np.pi * np.outer(np.arange(m), np.arange(m)) / m)
    f = np.fft.fft(t, axis=1)
    shifts = np.zeros((1, n), int)
    costs = np.zeros(1)
    history = np.zeros((1, delay, m), complex)
    history[:, -1] = W[:, 0, 0] * f[0]
    for i in range(1, n):
        prev = np.einsum("jm,bjm->bm", W[:, i, :i].T * f[:i], bases[shifts[:, :i]])
        curr = W[:, i, i] * f[i]
        base = costs + np.sum(abs(prev) ** 2, axis=1) / m
        loss = (base[:, None] + 2 * np.fft.ifft(prev * curr.conj()).real).ravel()
        ids = np.argpartition(loss, min(beam * 4, len(loss)) - 1)[: beam * 4]
        wave = prev[ids // m] + bases[ids % m] * curr
        losses = loss[ids]
        if i >= delay:
            j = i - delay
            bias = np.einsum("mj,bjm->bm", P[:, j:i, j], history)
            mu = np.fft.ifft(bias[ids // m] + wave * P[:, i, j], axis=1).real
            losses += weight * _correction(mu, var[j])
        top = np.argpartition(losses, min(beam, len(losses)) - 1)[:beam]
        costs = losses[top]
        shifts = shifts[ids[top] // m]
        shifts[:, i] = ids[top] % m
        history = np.roll(history[ids[top] // m], -1, axis=1)
        history[:, -1] = wave[top]
    return shifts


def restore(data, q):
    return np.take_along_axis(
        data, (np.arange(data.shape[1]) - q[:, None]) % data.shape[1], 1
    )


def recover(data, order, std=0.62, beam=64, starts=4, solver=None):
    """Return directed cycle, cam shifts and fitted loss, with data in entry order.

    data should be scaled to physical tension units. Pass rollers._solve
    as solver to rerank the best few candidates by a binary fit.
    """
    n, m = data.shape
    kernel = np.zeros((n, m))
    for i in range(4):
        kernel[i, i * i + np.arange(-2, 3)] = 1
    f = np.fft.fft2(kernel)
    spec = abs(f) ** 2 + std**2
    var = np.mean(std**2 / spec)
    filters = _filters(kernel, std, 4)
    candidates = []
    for direction in (1, -1):
        cycle = np.asarray(order)[(direction * np.arange(m)) % m]
        t = data[:, cycle]
        sets = []
        for r in np.arange(starts) * n // starts:
            qs = _beam(np.roll(t, -r, axis=0), filters, beam)
            qs = np.roll(qs, r, axis=1)
            sets.append((qs - qs[:, :1]) % m)
        qs = np.unique(np.vstack(sets), axis=0)
        rows = np.take_along_axis(t[None], (np.arange(m) - qs[:, :, None]) % m, 2)
        z = np.fft.fft2(rows)
        loss = np.mean(abs(z) ** 2 / spec, axis=(1, 2))
        mu = np.fft.ifft2(z * f.conj() / spec).real
        loss += _correction(mu, var).sum(1)
        for j in np.argsort(loss)[:3]:
            candidates.append((float(loss[j]), cycle, qs[j]))
    if solver is not None:

        def fit(candidate):
            _, cycle, q = candidate
            y = restore(data[:, cycle], q)
            cmds, _ = solver(y, np.ones_like(y), f, robust=True)
            return np.mean((np.fft.ifft2(np.fft.fft2(cmds) * f).real - y) ** 2)

        candidates = [(fit(c), c[1], c[2]) for c in candidates]
    loss, cycle, q = min(candidates, key=lambda c: c[0])
    return cycle, q, loss
