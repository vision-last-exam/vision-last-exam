#!/usr/bin/env python3
"""Solvability check for art-halftone-screen-001.

Reads the committed real scan, computes the 2D Fourier magnitude of the
grayscale luminance, locates the global strongest halftone lattice peak
in 0.30-0.55 cycles/px across the full frequency plane (no quadrant restriction), refines it by sub-pixel centroid, and verifies the
recovered frequency/angle against tests/gt.json and stated tolerances.
"""
import json
import math
import sys
from pathlib import Path
import numpy as np
from PIL import Image


def measure(img: np.ndarray):
    a = img.astype(np.float32)
    a -= a.mean()
    h, w = a.shape
    win = np.hanning(h)[:, None] * np.hanning(w)[None, :]
    F = np.abs(np.fft.fftshift(np.fft.fft2(a * win)))
    cy, cx = h // 2, w // 2
    fy = (np.arange(h) - cy)[:, None] / h
    fx = (np.arange(w) - cx)[None, :] / w
    rad = np.hypot(fy, fx)
    mask = (rad > 0.30) & (rad < 0.55)
    idx = np.unravel_index(np.argmax(np.where(mask, F, -1)), F.shape)
    y0, y1 = idx[0] - 4, idx[0] + 5
    x0, x1 = idx[1] - 4, idx[1] + 5
    patch = F[y0:y1, x0:x1]
    yy, xx = np.mgrid[y0:y1, x0:x1]
    wgt = np.clip(patch - patch.min(), 0, None)
    py = float((yy * wgt).sum() / wgt.sum())
    px = float((xx * wgt).sum() / wgt.sum())
    freq = math.hypot(py - cy, px - cx) / h * 1000.0
    ang = math.degrees(math.atan2(py - cy, px - cx)) % 90.0
    return freq, ang, int(idx[0] - cy), int(idx[1] - cx)


def main():
    task = Path(__file__).resolve().parent.parent
    img = np.asarray(Image.open(task / 'environment' / 'assets' / 'halftone_scan.png').convert('L'))
    gt = json.loads((task / 'tests' / 'gt.json').read_text())
    freq, ang, ky, kx = measure(img)
    ef = float(gt['expected_frequency_cycles_per_1000px'])
    ea = float(gt['expected_angle_deg'])
    df = abs(freq - ef)
    da = abs(ang - ea) % 90
    da = min(da, 90 - da)
    print('image', img.shape, 'peak_offset', (ky, kx))
    print(f'recovered frequency={freq:.6f} cycles/1000px angle={ang:.6f} deg')
    print(f'gt        frequency={ef:.6f} cycles/1000px angle={ea:.6f} deg')
    print(f'errors    dfreq={df:.6f} (tol {gt["frequency_tolerance"]}) dang={da:.6f} (tol {gt["angle_tolerance_deg"]})')
    # quadrant stability
    h, w = img.shape
    for name, sl in [('TL', img[:850, :850]), ('TR', img[:850, 850:]), ('BL', img[850:, :850]), ('BR', img[850:, 850:])]:
        f, a, _, _ = measure(sl)
        print(f'  {name}: freq={f:.3f} angle={a:.3f}')
    if df > 1e-6 or da > 1e-6:
        print('MISMATCH', file=sys.stderr)
        return 1
    print('OK: halftone lattice parameters recovered from real scan pixels')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
