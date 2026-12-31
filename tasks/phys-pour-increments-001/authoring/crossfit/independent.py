"""Frame-difference boundary and resonance extrapolation after demixing.
Call estimate(v, cal, z) with the 32 grayscale movies and two audio matrices.
"""

import numpy as np
from scipy.ndimage import gaussian_filter1d as gf


def optics(v):
    d = np.abs(np.diff(v.astype("f"), axis=1))
    # Pool motion by horizontal strip and fit a rising line to its leading edge.
    t = (np.arange(42) - 20.5) / 30
    y = np.arange(160)
    res = []
    for q in d:
        channels = np.stack([q[:, :, j : j + 12].mean(-1) for j in range(0, 54, 10)])
        channels = gf(channels, 2, axis=2)
        channels = channels / (channels[:, :, 40:145].mean((1, 2), keepdims=True) + 1)
        step = channels - np.roll(channels, 8, axis=2)
        step = step * np.array([1.8, 1.1, 0.7, 0.6, 0.75, 0.95])[:, None, None]
        score = step.mean(0)
        speeds = np.arange(5, 27)
        idx = (
            np.rint(y[None, :, None] - t[:, None, None] * speeds[None, None, :])
            .astype(int)
            .clip(0, 159)
        )
        r = score[np.arange(42)[:, None, None], idx].mean(0)
        r[:49] = 0
        r[143:] = 0
        r = r / (1 + 0.0015 * (speeds - 15) ** 2)
        iy, _ = np.unravel_index(np.argmax(r), r.shape)
        w = np.exp(14 * (r / r.max() - 1)) * (abs(y - iy) < 8)[:, None]
        line = (w * y[:, None]).sum() / w.sum()
        vel = (w * speeds).sum() / w.sum()
        res.append((line, vel))
    return np.array(res).T


def neck(v):
    a = v.mean(1)[:, :20, 18:46].mean(-1)
    w = np.exp(-a / 14)
    return (w * np.arange(20)).sum(1) / w.sum(1)


def front(v, line, vel):
    out = []
    for j, t in enumerate(v):
        idx = np.arange(-25, 26)[:, None] + np.rint(
            line[j] - (np.arange(42) - 20.5)[None, :] * vel[j] / 30
        ).astype(int)
        x = np.abs(np.diff(t.astype("f"), axis=0))
        m = x[np.arange(42)[None, :], idx.clip(0, 159)]
        m[idx >= 158] = 0
        p = gf((np.maximum(m - 3, 0) ** 0.7).mean(axis=(1, 2)), 1.5)
        low, high = p[:10].mean(), p[18:36].max()
        out.append(
            np.mean([np.argmax(p > low + (high - low) * k) - 25 for k in [0.4, 0.6]])
        )
    return np.array(out)


def spectrum(x):
    W = np.lib.stride_tricks.sliding_window_view(x, 4800, axis=1)[:, ::640, :]
    S = abs(np.fft.rfft(W * np.hanning(4800), axis=-1))[:, :, :690]
    from scipy.ndimage import gaussian_filter

    return gaussian_filter(np.log(1 + S), (0, 1.4, 1.2))


def ridges(S):
    B = S - gf(S, 20, axis=-1)
    t = np.linspace(-0.667, 0.667, S.shape[1])

    # Test constant rates of change in effective air-column length.
    def ridge(f, L, H, D):
        u = np.arange(L, H + 1, D)
        w = np.arange(7, 27)
        curve = u[None, :, None] / (
            1 - u[None, :, None] * w[None, None, :] * t[:, None, None] / f
        )
        idx = np.minimum(np.rint(curve / 10).astype(int), S.shape[-1] - 1)
        out = []
        for s, b in zip(S, B):
            val = b[np.arange(len(t))[:, None, None], idx]
            # avoid silence or near silence where separation errors dominate
            power = s[:, 38:95].max(axis=1)
            weight = np.exp(-np.maximum(np.percentile(power, 80) - 1 - power, 0)) * (
                1 - 0.65 * (t / 0.67) ** 2
            )
            e = np.average(np.minimum(val, 2), axis=0, weights=weight)
            e = e / (1 + 0.0008 * (w - 15) ** 2)
            q = np.exp(25 * (e / e.max() - 1))
            out.append(
                [(q * u[:, None]).sum() / q.sum(), (q * w).sum() / q.sum(), e.max()]
            )
        return np.array(out).T

    return ridge(46000, 365, 815, 5), ridge(174000, 1800, 4300, 20)


def estimate(v, cal, z):
    n = len(cal)
    line, vel = optics(v)
    upper = front(v, line, vel)
    air = line - neck(v) + 0.6 * (upper + 3.0)
    low, high = ridges(spectrum(np.concatenate([cal, z])))

    # Fundamental lies between long-pipe and Helmholtz scaling.
    # Interpolate their inverse power laws, with higher-mode cross-check.
    def fit(f, p):
        coord = (500 / f) ** p
        coeff = np.polyfit(coord[:n], air[:n], 1)
        return np.polyval(coeff, coord[n:])

    h0 = fit(low[0], 1.48)
    h1 = fit(high[0], 1.0)
    # Reject weak overtone tracks inconsistent with the fundamental.
    blend = np.where(
        np.abs(h0 - h1) < 7, np.clip(1.6 * high[2, n:] - 0.20, 0.15, 0.8), 0
    )
    later = h0 * (1 - blend) + h1 * blend
    return np.round(np.pi * 3.25**2 * (air[n:] - later) / 10, 1)
