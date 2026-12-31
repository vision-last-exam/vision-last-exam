"""Reconstruct a field with a periodic unknown Fourier-plane piston mask."""

import cv2
import numpy as np
from scipy import fft
from unwrap import smooth_sync, sync


def decode_frame(bgr, guides, steps=72, gold=False, lift=sync, capture=None):
    # Isolate the registration channel and the coherent interference field.
    b, g, r = np.moveaxis(bgr.astype("float32"), -1, 0)
    signal = (2 * r - g - b + 1j * np.sqrt(np.float32(3)) * (g - b)) / 1.5
    m = ((r + g + b) / 3 - 44) / 0.72
    valid = (b.astype(float) + g + r) > 120
    left, right = guides(cv2.GaussianBlur(m, (5, 5), 0.7))
    y, x = np.mgrid[: m.shape[0], : m.shape[1]]
    low, hi = [np.polyval(np.polyfit(t[:, 1], t[:, 0], 1), y) for t in (left, right)]
    gate = (x > low + 18) & (x < hi - 18)
    active = gate.copy()
    active[:40, :] = active[-40:, :] = False
    active[gate & (cv2.GaussianBlur(m, (5, 5), 0.95) > 55)] = True
    # The unpolarized guard region contributes zeros. On the rail strips,
    # use paint chromaticity scaled by the measured mean brightness.
    ref = np.zeros_like(signal)
    for cap in (y < 33, y > m.shape[0] - 34):
        idx = cap & (x > 110) & (x < m.shape[1] - 110) & (m > 60)
        if np.sum(idx) > 12000:
            rr, gg, bb = (0.9 * 1.35, 0.96 * 1.04, 0.42) if gold else (0.9, 0.96, 1)
            ref[idx] = (
                (2 * rr - gg - bb + 1j * np.sqrt(3) * (gg - bb))
                / (rr + gg + bb)
                * m[idx]
            )
            active[idx] = False

    def side(line):
        return abs(x - line) < 13

    col = (np.array([49, 137, 201]), np.array([191, 104, 45]))
    if m[side(low)].mean() < m[side(hi)].mean():
        col = col[::-1]
    for line, paint, points in zip([low, hi], col, [left, right]):
        rr, gg, bb = paint
        target = (2 * rr - gg - bb + 1j * np.sqrt(3) * (gg - bb)) / (rr + gg + bb)
        ref[side(line)] = target * m[side(line)]
        for x0, y0 in points:
            cv2.circle(
                ref.view(np.float32).reshape(*ref.shape, 2),
                (int(x0), int(y0)),
                10,
                (0, 0),
                -1,
            )
    support = active & valid
    signal[~valid] = 0
    signal = lift(np.sqrt(signal * abs(signal)))
    if capture is not None:
        capture[:] = [signal]
    signal = (
        cv2.GaussianBlur(signal.view(np.float32).reshape(*m.shape, 2), (5, 5), 0.48)
        .view(np.complex64)
        .reshape(m.shape)
    )

    # Periodicity in the Fourier plane limits mixing to the 48 by 32
    # replicas spaced 23 rows and 48 columns apart in image coordinates.
    def blocks(f):
        return np.ascontiguousarray(
            f.reshape(48, 23, 32, 48).transpose(1, 3, 0, 2)
        ).reshape(-1, 48, 32)

    def full(f):
        return f.reshape(23, 48, 48, 32).transpose(2, 0, 3, 1).reshape(m.shape)

    y = fft.fft2(blocks(signal))
    s = blocks(support)
    reference = blocks(ref)
    # Initialize inverse phase by the correlation with fixture-only data.
    phase = (fft.fft2(reference) * y.conj()).sum(0)
    phase /= np.maximum(abs(phase), 0.001)
    energy = np.sum(abs(y) ** 2, axis=0)
    prev = phase
    for i in range(steps):
        x = fft.ifft2(y * phase)
        # Start with the convex image support condition alone. After warm-up,
        # relax toward the two physical classes, support and polarized cloth.
        if i > 45:
            field = abs(x)
            target = (
                x * (field > 33) * 0.4 * (63 / (field + 1e-10)) + x * (field > 33) * 0.6
            )
        else:
            target = x
        # Projected gradient update on the complex unit circle with momentum.
        corr = (fft.fft2(target * s + reference) * y.conj()).sum(0)
        u = phase + 1.4 * (corr / energy - phase)
        q = u / np.maximum(abs(u), 1e-6)
        phase, prev = q + 0.7 * (q - prev), q
    z = full(fft.ifft2(y * prev))
    return m, z, active, prev


def restore(bgr, guides, diagnostics=None):
    capture = []
    m, z, active, piston = decode_frame(bgr, guides, capture=capture)
    a = abs(z)
    if np.mean((a > 21) & (a < 36)) > 0.07:
        # A gold clamp violates the silver-color initialization. Try gold if
        # too many pixels have intermediate contrast after the first pass.
        m, z, active, piston = decode_frame(bgr, guides, gold=True, capture=capture)
        a = abs(z)
    fraction = float(np.mean((a > 21) & (a < 36)))
    if fraction >= 0.07:
        # Restart from locally averaged second harmonic if raw edge
        # confidences lead to disconnected sign domains.
        m, z, active, piston = decode_frame(
            bgr, guides, lift=smooth_sync, capture=capture
        )
        a = abs(z)
        fraction = float(np.mean((a > 21) & (a < 36)))
    if fraction >= 0.07:
        # Repeat the optical initialization using a different reliability
        # ordering on the sign graph. Test both visible clamp colors.
        for gold, wrapped in (
            (False, False),
            (True, False),
            (False, True),
            (True, True),
        ):
            m, z, active, piston = decode_frame(
                bgr,
                guides,
                gold=gold,
                capture=capture,
                lift=lambda x, wrapped=wrapped: sync(
                    x, regularize=True, circular=wrapped
                ),
            )
            a = abs(z)
            fraction = float(np.mean((a > 21) & (a < 36)))
            if fraction < 0.07:
                break
    assert fraction < 0.07
    if diagnostics is not None:
        diagnostics.append((fraction, piston, capture[0], z))
    # A synthetic common intensity for segmentation does not change phase.
    m[active] = 32 + 1.65 * a[active]
    rgb = np.stack(
        [
            m + (z * np.exp(-1j * angle)).real
            for angle in (0, 2 * np.pi / 3, 4 * np.pi / 3)
        ],
        axis=-1,
    )
    return np.uint8(np.clip(rgb[:, :, ::-1], 0, 255))
