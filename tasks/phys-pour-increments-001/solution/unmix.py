"""Localize the emitters, register the recorders and unmix the waveforms."""

import numpy as np
from scipy import fft
from scipy.optimize import linear_sum_assignment

MARKS = [
    0,
    1,
    3,
    4,
    6,
    8,
    9,
    10,
    13,
    15,
    16,
    18,
    19,
    20,
    22,
    23,
    24,
    26,
    27,
    30,
    32,
    33,
    35,
    36,
    37,
    39,
    41,
    42,
]


RATES = np.arange(-9, 10, 3)


def spectra(samples):
    n = len(samples)
    f = fft.rfftfreq(n, 1 / 48000)
    keep = (f >= 2600) & (f <= 11000)
    out = []
    for r in RATES:
        u = warp(samples, np.full(28, r), True)
        z = fft.rfft((u.T * np.hanning(n)).astype(np.float32), axis=1)
        z *= keep[None, :]
        z /= np.maximum(abs(z), np.max(abs(z), axis=1, keepdims=True) * 1e-4)
        out.append(z)
    return np.stack(out)


def top(z):
    a, b = np.where(~np.eye(28, dtype=bool))
    lag = np.arange(-3528, 3528)
    options = []
    for index, zw in enumerate(z):
        for ids in np.array_split(np.arange(len(a)), 16):
            tmp = fft.irfft(zw[b[ids]] * z[3, a[ids]].conj(), axis=-1)[:, lag]
            block = tmp.reshape(len(ids), -1, 42).transpose(0, 2, 1).copy()
            for sign in [-1, 1]:
                x = block * sign
                k = np.partition(x, -10, axis=2)[:, :, -10:].sum(axis=2)
                pos, col = np.unravel_index(k.argmax(), k.shape)
                j = ids[pos]
                grab = np.argsort(-x[pos, col])[:12] - 84
                options.append((k[pos, col], a[j], b[j], sign, col, index, grab))
    return sorted(options, reverse=True)


def tryline(z, i, j, sg, col, index, k):
    ch = np.setdiff1d(np.arange(28), [i, j])
    left = fft.irfft(z[:, ch] * z[3, i].conj(), axis=-1)
    right = fft.irfft(z[:, ch] * z[index, j].conj(), axis=-1) * sg
    marks = np.asarray(MARKS)[1:-1]
    x = marks[:, None] * k[None, :]
    near = x[:, None, :] + np.arange(-2600, 2601)[None, :, None]
    far = near - (col + 42 * k)
    best = np.zeros((26, 26))
    phase = np.zeros((26, 26), dtype=int)
    dr = np.zeros((26, 26), dtype=int)
    sign = np.zeros((26, 26), dtype=int)
    for channel in range(26):
        for q, r in enumerate(RATES):
            a = left[q, channel]
            b = right[q, channel]
            score = (a[near] + b[far]).sum(axis=-1)
            arg = abs(score).argmax(axis=1)
            peak = score[np.arange(26), arg]
            use = abs(peak) > best[channel]
            phase[channel, use] = arg[use] - 2600
            dr[channel, use] = r
            sign[channel, use] = np.sign(peak[use]).astype(int)
            best[channel, use] = abs(peak[use])
    row, cols = linear_sum_assignment(-best)
    m = np.zeros(28, dtype=int)
    b = np.zeros(28, dtype=int)
    p = np.ones(28, dtype=int)
    r = np.zeros(28, dtype=int)
    m[ch] = marks[cols]
    m[j] = 42
    b[ch] = phase[row, cols]
    b[j] = col
    p[ch] = sign[row, cols]
    p[j] = sg
    r[ch] = dr[row, cols]
    r[j] = RATES[index]
    score = best[row, cols]
    best[row, cols] = -np.inf
    return score.sum(), m, b, p, r, np.min(score / best.max(axis=1))


def register(y, diagnostics=None):
    z = spectra(y)
    opts = top(z)
    score, i, j, sg, col, index, k = opts[0]
    _, m, b, p, r, mr = tryline(z, i, j, sg, col, index, k)
    corrected = warp(y * p, r, True)
    d, ratios = angular_fit(corrected, np.arange(-80, 81), m, b)
    shift = int(round((d.sum() + 9) / 12))
    d -= shift
    b += m * shift
    if diagnostics is not None:
        diagnostics.update(
            marks=m.tolist(),
            offsets=b.tolist(),
            polarity=p.tolist(),
            drift=r.tolist(),
            delays=d.tolist(),
            mark_ratio=float(mr),
            direction_ratio=ratios[-1],
            direction_ranking=(k - shift).tolist(),
            endpoint_ratio=float(score / opts[1][0]),
        )
    return d, m, b, p, corrected


def angular_fit(samples, directions, marks, offsets):
    n = len(samples)
    bins = np.linspace(2600 * n / 48000, 11000 * n / 48000, 640).round().astype(int)
    omega = 2 * np.pi * bins / n
    spec = fft.rfft(samples.T * np.hanning(n), axis=1)[:, bins].T
    y = spec / np.linalg.norm(spec, axis=1, keepdims=True)
    travel = offsets[:, None] + (marks[:, None] - 21) * directions[None, :]
    A = np.exp(-1j * omega[:, None, None] * travel)
    A = np.ascontiguousarray(A.transpose(0, 2, 1))
    A /= np.sqrt(len(marks))
    picked = []
    ratios = []
    for _ in range(12):
        corr = A.conj() @ y[:, :, None]
        score = (abs(corr[:, :, 0]) ** 2).sum(axis=0)
        score[picked] = 0
        idx = np.argsort(-score)[:2]
        ratios.append(float(score[idx[0]] / score[idx[1]]))
        j = idx[0]
        picked.append(j)
        q = A[:, j : j + 1, :].copy()
        y -= q[:, 0, :] * corr[:, j, :]
        A -= (A @ q.conj().transpose(0, 2, 1)) * q
        A[:, picked, :] = 0
        norms = np.linalg.norm(A, axis=2)
        A /= np.maximum(norms[:, :, None], 0.08)
    return np.sort(directions[picked]), ratios


def recover(samples, diagnostics=None, reg=0.0002, rounds=40):
    data = np.asarray(samples, dtype=float)
    d, m, b, p, data = register(data, diagnostics)
    travel = b[:, None] + (m[:, None] - 21) * d[None, :]
    energy = (data**2).sum(axis=0)
    gain = np.ones(data.shape[1])
    pad = 2400
    y = np.pad(data.T, ((0, 0), (pad, pad)))
    n = y.shape[1]
    omega = 2 * np.pi * np.arange(n // 2 + 1) / n
    A = np.exp(-1j * omega[:, None, None] * travel).astype(np.complex64)
    P = np.empty((len(A), len(d), len(m)), np.complex64)
    for start in range(0, len(A), 1024):
        a = A[start : start + 1024]
        at = a.conj().transpose(0, 2, 1)
        P[start : start + 1024] = np.linalg.solve(at @ a + reg * np.eye(len(d)), at)
    previous = y.copy()
    for it in range(rounds):
        spec = fft.rfft(y, axis=1).T.astype(np.complex64)
        x = P @ spec[:, :, None]
        if it != rounds - 1:
            z = fft.irfft((A @ x)[:, :, 0].T, n=n)
            gain = (z[:, pad:-pad] * data.T).sum(axis=1) / energy
            gain += 1 - gain.mean()
            z[:, pad:-pad] = gain[:, None] * data.T
            y = z + it / (it + 3) * (z - previous)
            previous = z
    if diagnostics is not None:
        diagnostics["gain"] = (p * gain).tolist()
    return fft.irfft(x[:, :, 0].T, n=n)[:, pad:-pad]


def warp(data, drift, inverse=False):
    from scipy.ndimage import map_coordinates

    n = len(data)
    axis = np.arange(n) - n // 2
    factor = 1.0 + drift / (n // 2)
    if inverse:
        factor = 1 / factor
    return np.stack(
        [
            map_coordinates(x, [(axis * f + n // 2)], order=5, mode="reflect")
            for x, f in zip(data.T, factor)
        ],
        axis=1,
    )
