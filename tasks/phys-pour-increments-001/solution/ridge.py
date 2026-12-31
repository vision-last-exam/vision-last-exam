"""Local cavity-resonance fit for a water-filled bottle."""

import numpy as np
from scipy import ndimage, signal


def fit(x, sr=48000, *, block=1200, step=80):
    """Return center Hz, slope in Hz/s, ridge score and competing-path margin.

    Input x is mono audio. The last two diagnostics are dimensionless.
    Block and hop lengths refer to samples at the internal 4 kHz rate.
    """
    x = signal.resample_poly(np.asarray(x, dtype=float), 4000, sr)
    a = np.lib.stride_tricks.sliding_window_view(x, block)[::step]
    t = (np.arange(len(a)) * step + (block - len(x)) / 2) / 4000
    z = np.abs(np.fft.rfft(a * np.hanning(block), 2000)[:, 150:600])

    # Compress and normalize each spectrum. Cap the influence of splashes.
    noise = np.percentile(z, 38, axis=1, keepdims=True)
    y = np.log1p(z / (noise + np.percentile(noise, 25) * 0.1 + 1e-18))
    y -= np.median(y, axis=1, keepdims=True)
    ss = ndimage.gaussian_filter1d(y, 7, axis=1)
    ss = ss - 0.2 * ndimage.gaussian_filter1d(ss, 32, axis=1)
    ss = np.clip(ss, -0.7, 1.8)

    # For local constant flow and a fixed neck, the inverse squared
    # frequency of the cavity mode is approximately affine in time.
    center = np.arange(356, 884, 2, dtype=float)
    rates = np.geomspace(0.15e-6, 1.8e-6, 25)
    f = center[None, :, None]
    k = rates[:, None, None] * (f / 550) ** (-0.5)
    profile = f / np.sqrt(np.maximum(0.2, 1 - 2 * k * f * f * t[None, None, :]))
    ix = np.round((profile - 300) / 2).astype(int)
    w = np.exp(-0.5 * (t / 0.46) ** 2)
    v = ss[np.arange(len(t)), np.clip(ix, 0, ss.shape[1] - 1)]
    v[(ix < 0) | (ix >= ss.shape[1])] = 0
    score = (
        np.sum(v * w, axis=-1) / w.sum() - 0.11 * np.log(rates[:, None] / 0.7e-6) ** 2
    )

    # Average nearby solutions while suppressing distant competing modes.
    best = np.unravel_index(score.argmax(), score.shape)
    peak = score.max()
    weights = np.exp((score - peak) * 16)
    p = weights.sum(axis=0)
    p *= np.exp(-0.5 * ((center - center[best[1]]) / 65) ** 2)
    estimate = np.average(center, weights=p)
    rate = np.average(rates, weights=weights.sum(axis=1))
    slope = rate * (estimate / 550) ** (-0.5) * estimate**3
    margin = peak - score[:, abs(center - estimate) > 55].max()
    return float(estimate), float(slope), float(peak), float(margin)


def ridge(x, sr=48000):
    return fit(x, sr)[0]
