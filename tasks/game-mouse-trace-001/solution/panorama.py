"""Wide-angle registration for fast turns outside the patch matcher's range."""

import numpy as np
from scipy.ndimage import gaussian_filter, map_coordinates
from scipy.signal import correlate

# Reproject into longitude/latitude at a quarter of the original center scale.
SCALE = 120
LAT, LON = np.mgrid[-44:40, -92:93].astype("float32") / SCALE


def panorama(image, pitch):
    """Backproject the angular grid through a pitched pinhole camera."""
    p = np.deg2rad(pitch)
    v = np.tan(LAT + p)
    z = np.cos(p) * np.cos(LON) + np.sin(p) * v
    x = 429.5 + 480 * np.sin(LON) / z
    y = 214.5 + 480 * (np.cos(p) * v - np.sin(p) * np.cos(LON)) / z
    patch = map_coordinates(image, [y, x], order=1, output="f", mode="nearest")

    # Normalize local contrast and ignore the region occupied by the weapon.
    detail = gaussian_filter(patch, 0.6) - gaussian_filter(patch, 2)
    normalized = detail / np.sqrt(gaussian_filter(detail**2, 3) + 6.25)
    visible = (x > 1) & (x < 858) & (y > 1) & (y < 427)
    return normalized * (visible & ((y < 294) | (x < 367)))


def registration(a, b):
    """Find the translation with the strongest partially normalized correlation."""
    h, w = a.shape
    dx, dy = 150, 27
    corr = correlate(a, b, mode="full", method="fft")
    corr = corr[h - 1 - dy : h + dy, w - 1 - dx : w + dx]
    yy, xx = np.mgrid[-dy : dy + 1, -dx : dx + 1]
    # Retain a mild preference for large overlap to suppress edge-only peaks.
    corr = corr / (h - np.abs(yy)) / (w - np.abs(xx)) ** 0.8 / w**0.2
    row, col = np.unravel_index(corr.argmax(), corr.shape)
    return (
        corr[row, col],
        np.degrees((col - dx) / SCALE),
        np.degrees((row - dy) / SCALE),
    )


def recover_turn(a, b, initial):
    """Override an unreliable local fit only when a large turn is well supported."""
    score, yaw, pitch = max(
        registration(panorama(a, p), panorama(b, p)) for p in range(-40, 41, 5)
    )
    if score >= 0.12 and abs(yaw) >= 10 and abs(yaw - np.degrees(initial[0])) > 5:
        return np.deg2rad([yaw, pitch])
    return initial
