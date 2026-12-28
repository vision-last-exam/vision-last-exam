#!/usr/bin/env python3
"""Solvability check for ind-thermography-void-001.

Verifies from the committed 16-bit PNG bands that:
1. the reference mask contains 12 connected defects with stable centroids;
2. every GT centre has a clear local thermal-contrast signature in at least
   one of the 30 provided bands (centre disk vs local annulus).
"""
import json, math
from pathlib import Path
import numpy as np
from PIL import Image


def local_contrast(img, x, y):
    h, w = img.shape
    yy, xx = np.ogrid[:h, :w]
    d = np.hypot(xx - x, yy - y)
    center = img[d <= 5.0]
    ring = img[(d >= 12.0) & (d <= 24.0)]
    if center.size == 0 or ring.size == 0:
        return 0.0
    med = float(np.median(ring))
    mad = float(np.median(np.abs(ring - med))) + 1e-6
    return abs(float(center.mean()) - med) / (1.4826 * mad)


def main():
    task = Path(__file__).resolve().parent.parent
    gt = json.loads((task / 'tests' / 'gt.json').read_text())
    defects = [(float(x), float(y)) for x, y in gt['defects']]
    mask = np.asarray(Image.open(task / 'authoring' / 'evidence' / 'reference_mask.png')) > 0
    import cv2
    n, lab, stats, cents = cv2.connectedComponentsWithStats(mask.astype(np.uint8), 8)
    assert n - 1 == 12, n - 1
    cand = sorted([(float(cents[i][0]), float(cents[i][1])) for i in range(1, n)], key=lambda p: (p[1], p[0]))
    for x, y in defects:
        assert min(math.hypot(x - cx, y - cy) for cx, cy in cand) < 0.01

    bands = sorted((task / 'environment' / 'assets' / 'thermo_bands').glob('band_*.png'))
    assert len(bands) == 30
    im16 = np.asarray(Image.open(task / 'environment' / 'assets' / 'thermo_bands' / 'band_16.png'), dtype=np.float32) / 65535.0
    # dark contrast (local ring median minus centre disk mean) for all 12 mask components
    scores = []
    for i in range(1, n):
        x, y = float(cents[i][0]), float(cents[i][1])
        yy, xx = np.ogrid[:480, :640]
        d = np.hypot(xx - x, yy - y)
        dark = float(np.median(im16[(d >= 10) & (d <= 20)]) - im16[d <= 4].mean())
        scores.append((dark, x, y))
    shown = []
    for x, y in defects:
        dark = min(scores, key=lambda s: math.hypot(s[1] - x, s[2] - y))[0]
        shown.append(dark)
        print(f'target defect ({x:6.1f},{y:6.1f}): band16 dark contrast={dark:.3f}')
    others = [s[0] for s in scores if min(math.hypot(s[1] - x, s[2] - y) for x, y in defects) > 10]
    print('other mask defects band16 dark contrast range:', round(min(others), 4), round(max(others), 4))
    assert min(shown) > 0.15 and max(others) < 0.08
    print('OK: four target defects are strongly and uniquely visible in band_16')


if __name__ == '__main__':
    main()
