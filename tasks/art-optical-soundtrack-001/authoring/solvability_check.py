#!/usr/bin/env python3
"""Solvability check for art-optical-soundtrack-001."""
import json
from pathlib import Path
import cv2
import numpy as np

def main():
    root = Path(__file__).resolve().parent.parent
    gt = json.loads((root / 'tests' / 'gt.json').read_text())
    img = cv2.imread(str(root / 'environment' / 'assets' / 'lyre_strings.png'))
    assert img is not None and img.shape[:2] == (1600, 1600), img.shape if img is not None else None
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(float)
    y = int(gt['scanline_y'])
    row = cv2.GaussianBlur(g[y:y+1, :], (5, 1), 0).ravel()
    th = np.median(row) + 15
    peaks = []
    inpk = False
    for i, v in enumerate(row):
        if v > th and not inpk:
            start = i
            inpk = True
        if v <= th and inpk:
            inpk = False
            seg = row[start:i]
            peaks.append(start + int(np.argmax(seg)))
    # Remove wood side frames outside the string region (keep x 200..1200)
    peaks = [p for p in peaks if 200 <= p <= 1200]
    print('row y:', y, 'bright peaks:', peaks)
    assert len(peaks) == gt['count'] == 8
    for p, q in zip(peaks, gt['x_coords']):
        assert abs(p - q) <= 20, (p, q)
    print('OK: 8 strings recovered at scanline y=900 within tolerance of GT')
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
