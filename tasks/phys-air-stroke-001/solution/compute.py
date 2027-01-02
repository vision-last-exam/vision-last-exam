"""Locate the travelling disturbance and resolve the side of each pass."""
import json
import os
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter1d
from scipy.signal import butter, sosfiltfilt


def read(root, name):
    traces = []
    for index in range(5):
        sheet = np.asarray(Image.open(root / f"{name}{index}.png"))
        tiles = sheet.reshape(12, 151, 15, 230).transpose(0, 2, 1, 3)
        frames = tiles.reshape(180, 151, 230)
        if not traces:
            row, col = np.where(frames[0])
        traces.append(frames[:, row, col])
    velocity = (np.concatenate(traces).astype(float) - 32768) * 1e-6
    return col - 110, row - 70, velocity


def arrival(t, x, weights):
    """Vote for a moving axis in mm and ms, interpolating at half-ms lags."""
    rows, cols = np.nonzero(weights)
    times = t[rows]
    stations = x[cols]
    votes = weights[rows, cols]

    def score(speed):
        bins = (times - stations / speed + 190) * 2
        lo = np.floor(bins).astype(int)
        hist = np.bincount(lo, weights=votes * (lo + 1 - bins), minlength=1200)
        hist += np.bincount(lo + 1, weights=votes * (bins - lo), minlength=1200)
        density = gaussian_filter1d(hist, 2.5)
        return density.max(), speed, density.argmax() / 2 - 190

    return max(map(score, np.r_[np.arange(-15, -.75, .025), np.arange(.75, 15, .025)]))


def traverse(x, y, velocity, lo=80, hi=850, radius=14, exponent=.6):
    t = np.arange(len(velocity)) / 5
    filt = butter(2, [lo, hi], fs=5000, btype="bandpass", output="sos")
    v = sosfiltfilt(filt, velocity, axis=0)
    envelope = abs(v) / np.maximum(1e-5, np.median(abs(v), axis=0))
    weights = np.clip(envelope - 2, 0, 6) ** 2
    weights /= weights.sum(0).clip(1) ** exponent
    _, vx, t0 = arrival(t, x, weights)

    # Fit the oblique centre line on the moving strip. Keep the sign of
    # distance from it even though each spot's activity is unsigned.
    strip = abs(x[None, :] - ((t - t0) * vx)[:, None]) < radius
    line = np.polyfit(x, y, 1, w=(weights * strip).sum(0))
    side = y - np.polyval(line, x)
    w = np.minimum(envelope, 8) * strip * (abs(side[None, :]) < 24)
    mass = w.sum(1)
    lateral = (w @ side) / np.maximum(mass, mass.max() * .45)
    speed = vx * np.hypot(1, line[0])

    # Eliminate anatomical drift slower than two cycles per traverse.
    hz = np.fft.rfftfreq(10000, 1 / 5000)
    spectrum = abs(np.fft.rfft(lateral, n=10000))
    spectrum[hz < 2000 / (np.ptp(x) / abs(vx))] = 0
    return speed, spectrum, lateral


def identify(pair, *args):
    left, right = [traverse(*series, *args) for series in pair]
    combined = left[1] * right[1]
    hz = np.argmax(combined) / 2
    return {"A": float(left[0]), "B": float(right[0]), "hz": float(hz)}, combined


if __name__ == "__main__":
    root = Path(os.environ.get("VLE_WORKSPACE_DIR", "/workspace"))
    answer, _ = identify([read(root, name) for name in "AB"])
    (root / "answer.json").write_text(json.dumps(answer) + "\n", encoding="utf-8")
