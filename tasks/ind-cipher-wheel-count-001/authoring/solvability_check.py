#!/usr/bin/env python3
"""Solvability check for ind-cipher-wheel-count-001.

Reads the 419 real lossless CT PNG slices, forms V[slice, row, column], and
detects the six coaxial wheel planes along the column axis solely from the
angular periodicity of their radial tick marks. No prior wheel-size list or
prompt knowledge is used: peaks are searched over k = 20..50 independently at
every column, then grouped into contiguous wheel intervals.

Prints the recovered counts and verifies them against tests/gt.json.
"""
import json
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image


def load_volume(slices_dir: Path) -> np.ndarray:
    files = sorted(slices_dir.glob("slice_*.png"))
    assert len(files) == 419, len(files)
    slices = [np.asarray(Image.open(f), dtype=np.float32) for f in files]
    vol = np.stack(slices)
    assert vol.shape == (419, 417, 191), vol.shape
    return vol


def tick_spectrum(face: np.ndarray):
    """Return (dominant division count, peak prominence) for one column slice."""
    lo, hi = np.percentile(face, [1, 99.7])
    img = np.clip((face - lo) / max(1.0, hi - lo), 0.0, 1.0).astype(np.float32)
    cy, cx = 209.0, 209.0
    angles = np.linspace(0.0, 2.0 * np.pi, 1440, endpoint=False)
    radii = np.linspace(145.0, 205.0, 60)
    profile = np.zeros_like(angles)
    for r in radii:
        yy = (cy + r * np.sin(angles)).astype(np.float32).reshape(1, -1)
        xx = (cx + r * np.cos(angles)).astype(np.float32).reshape(1, -1)
        profile += cv2.remap(img, xx, yy, cv2.INTER_LINEAR)[0]
    profile -= np.convolve(profile, np.ones(41) / 41, mode='same')
    spectrum = np.abs(np.fft.rfft(profile))
    ks = np.arange(20, 51)
    vals = spectrum[ks] / len(profile) * 2.0
    order = int(np.argmax(vals))
    k = int(ks[order])
    peak = float(vals[order])
    mask = np.ones(len(ks), dtype=bool)
    mask[max(0, order - 2): order + 3] = False
    second = float(vals[mask].max()) if mask.any() else 0.0
    return k, peak - second


def recover_counts(volume: np.ndarray):
    scores = [tick_spectrum(volume[:, :, x]) for x in range(volume.shape[2])]
    groups = []
    current = []
    for x, (k, prom) in enumerate(scores):
        if prom > 1.8:
            if current and x - current[-1][0] > 4:
                groups.append(current)
                current = []
            current.append((x, k, prom))
        elif current and x - current[-1][0] > 4:
            groups.append(current)
            current = []
    if current:
        groups.append(current)
    assert len(groups) == 6, [len(g) for g in groups]
    result = []
    intervals = []
    for group in groups:
        ks = [k for _, k, _ in group]
        dominant = max(set(ks), key=ks.count)
        result.append(dominant)
        intervals.append((group[0][0], group[-1][0], dominant))
    return result, intervals


def main():
    task = Path(__file__).resolve().parent.parent
    vol = load_volume(task / 'environment' / 'assets' / 'cipher_slices')
    counts, intervals = recover_counts(vol)
    gt = json.loads((task / 'tests' / 'gt.json').read_text())['expected_counts']
    print('volume', vol.shape)
    for lo, hi, k in intervals:
        print(f'column interval x={lo}..{hi} -> {k} radial ticks (prominence > 1.8)')
    print('recovered_counts', counts, 'gt', gt)
    if counts != gt:
        print('MISMATCH', file=sys.stderr)
        return 1
    print('OK: all six tick counts recovered directly from CT pixels without any prior size list')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
