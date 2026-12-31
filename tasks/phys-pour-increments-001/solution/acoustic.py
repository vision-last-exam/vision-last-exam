"""Inference from an ordinary reference waveform or one recovered mono source.

Add solution/ to sys.path before importing this file, as in decode.py.
"""

import numpy as np
from scipy.ndimage import median_filter
from ridge import ridge


def features(audio, *, suppress=True):
    """Inverse pitch and mean log spectral flatness from 48 kHz samples."""
    x = np.asarray(audio, dtype=float)
    frames = np.lib.stride_tricks.sliding_window_view(x, 4800)[::960]
    # A scalar recording gain cancels within each frame and frequency band.
    power = np.abs(np.fft.rfft(frames * np.hanning(4800))[:, 450:700]) ** 2
    power = np.maximum(power, np.finfo(float).tiny)
    # Quiet frames are vulnerable to narrow spectral lines from array aliases.
    # At 20 dB below the clip mean, limit peaks to 6 dB over a local median.
    quiet = np.median(power, axis=1) < 0.01 * power.mean()
    if suppress and quiet.any():
        bg = median_filter(power[quiet], size=(1, 31))
        power[quiet] = np.minimum(power[quiet], 4 * bg)
    flatness = np.log(power).mean(axis=1) - np.log(power.mean(axis=1))
    return (500 / ridge(x)) ** 2.5, flatness.mean()


def fit_predict(reference_features, heights, probe_features):
    """Fit from paired observations and return inferred later image rows."""
    _, texture = np.asarray(reference_features).T
    center = texture.mean()
    scale = max(1e-12, texture.std())

    def design(pairs):
        inv, flat = np.asarray(pairs).T
        z = np.clip((flat - center) / scale, -2.0, 2.0)
        return np.column_stack([np.ones_like(inv), inv, z])

    coefficients = np.linalg.lstsq(design(reference_features), heights, rcond=None)[0]
    return design(probe_features) @ coefficients


def later(refs, ref_heights, probes):
    """Return one estimate per probe, preserving the incoming source order."""
    return fit_predict(
        [features(x) for x in refs], ref_heights, [features(x) for x in probes]
    )
