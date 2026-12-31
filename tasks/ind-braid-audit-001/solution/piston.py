"""Refine the Fourier-plane calibration from distributed dark references."""

import cv2
import numpy as np
from scipy import fft


def blocks(f):
    return np.ascontiguousarray(
        f.reshape(48, 23, 32, 48).transpose(1, 3, 0, 2)
    ).reshape(-1, 48, 32)


def spatial(f):
    return np.ascontiguousarray(
        f.reshape(23, 48, 48, 32).transpose(2, 0, 3, 1).reshape(1104, 1536)
    )


def blur(f, sigma):
    if np.iscomplexobj(f):
        return (
            cv2.GaussianBlur(f.view(np.float32).reshape(*f.shape, 2), (0, 0), sigma)
            .view(np.complex64)
            .reshape(f.shape)
        )
    return cv2.GaussianBlur(f, (0, 0), sigma)


def match(raw, phase, pred, mask, view, guides, steps=11, probe=False, taps=None):
    # Iteratively estimate the signed output by correlating the forward model.
    signal = raw.copy()
    dark = (~mask) & (abs(spatial(fft.ifft2(fft.fft2(blocks(raw)) * phase))) < 13)
    dark[:65] = dark[-65:] = False
    missing = abs(raw) < 0.01
    yy, xx = np.mgrid[: raw.shape[0], : raw.shape[1]].astype(np.float32)
    xx /= raw.shape[1]
    yy /= raw.shape[0]
    cols = [np.ones_like(xx), xx, yy, xx * yy]
    for i in range(steps):
        y = fft.fft2(blocks(signal))
        z = spatial(fft.ifft2(y * phase))
        # Refresh the residual bilinear gain and phase twice as the
        # independent Fourier estimates cohere across the field.
        if i in (3, 6):
            valid = (abs(pred) > 22) & mask

            def grab(a, valid=valid):
                return a[::4, ::4][valid[::4, ::4]]

            D = np.column_stack([grab(c * pred) for c in cols])
            fit = np.linalg.lstsq(D, grab(z), rcond=1e-5)[0]
            pred = pred * sum(c * w for c, w in zip(cols, fit))
        z[dark] = 0
        z[mask] = pred[mask]
        scene = fft.fft2(blocks(z))
        fit = (scene * y.conj()).sum(0)
        phase = fit / abs(fit)
        u = spatial(fft.ifft2(scene * phase.conj()))
        signal = raw.copy()
        signal[(signal * u.conj()).real < 0] *= -1
        # Phase doubling preserves magnitude but doubles angular sensitivity.
        # Shrink only the noisier radial component toward the prediction.
        if i >= 3:
            r = (signal * u.conj()).real / (abs(u) ** 2 + 1)
            signal -= u * np.clip((r - 1) * 0.47, -0.5, 0.5)
        signal[missing] = u[missing]
    data = fft.fft2(blocks(signal))
    z = spatial(fft.ifft2(data * phase))
    # Estimate the phase from the low-frequency portion of the residual.
    # Forward propagation commutes with a translation-invariant smoothing.
    wideband = phase.copy()
    kernel = fft.fft2(blocks(blur(signal, 0.85)))
    power = (abs(kernel) ** 2).sum(0)
    for _ in range(5):
        res = fft.fft2(blocks(blur((pred - z) * (mask | dark), 0.85)))
        step = (kernel.conj() * res).sum(0) / power
        phase += 1.55 * step
        phase /= abs(phase)
        z = spatial(fft.ifft2(data * phase))
    if probe:
        return z
    # Recover the common phase from the painted strips, excluding holes.
    gray = cv2.cvtColor(view, cv2.COLOR_BGR2GRAY)
    rails = guides(gray)
    means = [
        np.mean(view[:, sl], axis=(0, 1)) for sl in (slice(0, 100), slice(-100, None))
    ]
    paints = [(49, 137, 201), (191, 104, 45)]
    if means[0][0] < means[0][2]:
        paints = paints[::-1]
    y, x = np.indices(gray.shape)
    value = 0j
    for t, (r, g, b) in zip(rails, paints):
        center = np.polyval(np.polyfit(t[:, 1], t[:, 0], 1), y[:, 0])
        ok = (abs(x - center[:, None]) < 10) & (abs(z) > 42)
        ref = 2 * r - g - b + 1j * np.sqrt(3) * (g - b)
        value += z[ok].sum() * ref.conjugate() / abs(ref)
    # JPEG chroma noise is correlated in the module's recorded channels.
    # Project into the actual detector basis before smoothing residuals.
    response = detector_fit(raw, wideband, z, pred, mask, dark, missing, taps)
    return response * np.exp(-1j * np.angle(value)), z


def detector_fit(raw, response, field, pred, mask, dark, missing, taps):
    def expand(a):
        return np.repeat(np.repeat(a, 12, axis=0), 12, axis=1)

    rot = expand(np.exp((2j * np.pi / 3) * taps[:, :, 0]).astype(np.complex64))
    reverse = expand((taps[:, :, 1] - taps[:, :, 0]) % 3 == 2)
    scene = field.copy()
    measured = raw * raw / np.maximum(abs(raw), 1.0e-6)
    for _ in range(9):
        scene[dark] = 0
        scene[mask] = pred[mask]
        spectrum = fft.fft2(blocks(scene))
        trial = spectrum * response.conj()
        wave = spatial(fft.ifft2(trial))
        unit = wave / np.sqrt(abs(wave) ** 2 + 1)
        difference = measured - unit * wave
        difference[missing] = 0
        camera = np.where(reverse, difference.conj(), difference) * rot
        err = blur(camera, 1.15) * rot.conj()
        err = np.where(reverse, err.conj(), err)
        # For W = U^2/|U| the two real differential components are
        # 1.5 unit dU and -0.5 unit^3 dU*. Backpropagate both terms.
        residual = 0.325 * (1.5 * unit.conj() * err - 0.5 * unit**3 * err.conj())
        residual[missing] = 0
        update = fft.fft2(blocks(residual))
        delta = (trial.conj() * update).imag.sum(0) / (abs(spectrum) ** 2).sum(0)
        scene += spatial(fft.ifft2(update * response))
        response *= np.exp(-1.1j * delta)
    return response
