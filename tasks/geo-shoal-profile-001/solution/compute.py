"""Recover local wave numbers in two directions from the rectified movie."""
import json
import os
from pathlib import Path

import cv2
import numpy as np
from scipy.ndimage import gaussian_filter


def frames(root):
    sheets = []
    for j in range(4):
        sheet = cv2.imread(str(root / f"sea{j}.png"), cv2.IMREAD_GRAYSCALE)
        tiles = sheet.reshape(16, 201, 16, 85).transpose(0, 2, 1, 3)
        sheets.append(tiles.reshape(-1, 201, 85))
    return np.concatenate(sheets).astype(np.float32)


def frequency_field(movie, n=256, lag=1, sy=5, sx=2.5):
    # 5 m posting, 2 Hz sampling. Keep waves short enough to resolve a bar
    # but long enough to measure signed phase over a 10 m baseline.
    hz = np.fft.rfftfreq(n, 0.5)
    band = (hz > 0.125) & (hz < 0.26)
    hann = np.hanning(n).astype(np.float32)[:, None, None]
    spectra = []
    for start in range(0, len(movie) - n + 1, n // 2):
        block = movie[start:start+n]
        spectra.append(np.fft.rfft((block - block.mean(0)) * hann, axis=0)[band])
    s = np.stack(spectra)
    result = []
    for axis in (2, 3):
        pairs = np.roll(s, -lag, axis=axis) * np.roll(s, lag, axis=axis).conj()
        cross = gaussian_filter(pairs.sum(0), (0, sy, sx))
        power = gaussian_filter(np.abs(pairs).sum(0), (0, sy, sx))
        result.append((np.angle(cross) / (10 * lag), np.abs(cross) / (power + .01)))
    (ky, cy), (kx, cx) = result
    # The same frequency must propagate coherently across the whole transect.
    coherence = np.median((cy * cx)[:, 10:190, 32:70], axis=(1, 2))
    return hz[band], kx, ky, coherence


def water_column(omega, kx, ky):
    k = np.clip(np.hypot(kx, ky), 0.01, 0.35)
    water = np.arctanh(np.minimum(omega**2 / (9.81 * k), 0.96)) / k
    return water.clip(1.0, 8.0)


def profile(depth):
    rows = np.r_[10:100:10, 110:200:10]
    return depth[rows, 40:49:2].mean(1)


def solve(movie):
    freq, kx, ky, coh = frequency_field(movie)
    j = int(np.argmax(coh))
    grid = water_column(2 * np.pi * freq[j], kx[j], ky[j])
    return profile(grid)


if __name__ == "__main__":
    workspace = Path(os.environ.get("VLE_WORKSPACE_DIR", "/workspace"))
    answer = {"depth_m": solve(frames(workspace)).tolist()}
    (workspace / "answer.json").write_text(json.dumps(answer) + "\n", encoding="utf-8")
