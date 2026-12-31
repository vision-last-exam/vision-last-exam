"""Blind two-mode air-column estimator, with the stepped tube as an effective geometry."""

import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.optimize import minimize
from scipy.special import logsumexp, softmax

TIMES = (np.arange(66) * 960 + 3072 - 34560) / 48000
ML_PER_ROW = np.pi * 3.25**2 / 10


def _frequency(rows, geometry, mode):
    # Body length and neck length are in mm, numerically also pixels.
    # Zero pressure at mouth, zero velocity at water. Continuity of flow
    # gives tan(k*body) tan(k*neck) = neck_area / body_area.
    shoulder, neck, ratio = geometry
    hz = np.arange(1200 if mode == 0 else 4500, 250, -1.0)
    k = 2 * np.pi * hz / 343000
    body = (np.arctan2(np.cos(k * neck), ratio * np.sin(k * neck)) + mode * np.pi) / k
    return np.interp(rows, body + shoulder, hz)


def _spectra(samples):
    # Two smoothing scales for each branch. Local dB excess is invariant
    # to overall level and discounts broad room and microphone coloration.
    window = np.hanning(6144)
    result = [[], []]
    for clip in samples:
        frames = np.lib.stride_tricks.sliding_window_view(clip, 6144)[::960]
        power = abs(np.fft.rfft(frames * window, 9600)[:, :1000]) ** 2
        for out, width in zip(result, (5, 14)):
            db = 10 * np.log10(gaussian_filter1d(power, width) + 1e-18)
            out.append(np.clip(db - gaussian_filter1d(db, width * 5), -8, 12))
    return tuple(np.array(out) for out in result)


def _geometry(rows, spectra):
    # Marginalize optical uncertainty and unknown flow rate separately
    # for each observation, sharing the geometry across all observations.
    displacement = np.arange(-9.0, 10.0)[:, None]
    speed = np.arange(8.0, 28.0, 2.0)
    center = rows[:, None, None] + displacement
    paths = center[..., None] - speed[:, None] * TIMES[::3]
    prior = -0.5 * ((displacement / 3.5) ** 2 + ((speed - 17) / 5) ** 2)
    clips = np.arange(len(rows))[:, None, None, None]
    frames = np.arange(0, len(TIMES), 3)

    def loss(params):
        score = prior
        for mode, (evidence, weight) in enumerate(zip(spectra, (1.0, 0.55))):
            pos = _frequency(paths, params, mode) / 5
            lo = pos.astype(int)
            left = evidence[clips, frames, lo]
            right = evidence[clips, frames, lo + 1]
            score = score + (weight / 0.2) * (left + (pos - lo) * (right - left)).mean(
                axis=-1
            )
        return -logsumexp(score, axis=(1, 2)).mean()

    fit = minimize(
        loss,
        [30.0, 45.0, 4.0],
        method="Nelder-Mead",
        bounds=[(0, 55), (20, 55), (1.2, 10)],
        options={"maxiter": 100, "xatol": 0.01},
    )
    return fit.x


def _levels(spectra, geometry):
    # A level changes nearly linearly over the excerpt. Pitch is nonlinear.
    centers = np.arange(35.0, 126.0, 0.5)
    speed = np.arange(6.0, 37.0)
    paths = centers[:, None, None] - speed[:, None] * TIMES
    penalty = 0.15 * ((speed - 19) / 9) ** 2

    def expected(scores, temp):
        weights = softmax(logsumexp(scores / temp, axis=-1), axis=-1)
        return weights @ centers

    def scan(evidence, mode):
        pos = _frequency(paths, geometry, mode) / 5
        lo = pos.astype(int)
        frames = np.arange(len(TIMES))
        out = []
        for clip in evidence:
            left = clip[frames, lo]
            right = clip[frames, lo + 1]
            out.append((left + (pos - lo) * (right - left)).mean(axis=-1))
        return np.asarray(out)

    fundamental = scan(spectra[0], 0)
    secondary = scan(spectra[1], 1)
    anchor = expected(fundamental - penalty, 0.19)
    # Avoid switching branches to an unrelated persistent high-frequency tone.
    consistency = 0.2 * ((centers[None, :, None] - anchor[:, None, None]) / 5.0) ** 2
    return expected(fundamental + 0.55 * secondary - 1.55 * penalty - consistency, 0.24)


def predict(rows, cal, z):
    rows = np.asarray(rows, dtype=float)
    geometry = _geometry(rows[:20], _spectra(cal))
    later = _levels(_spectra(z), geometry)
    return np.clip((rows[20:] - later) * ML_PER_ROW, 0.0, 1000.0)
