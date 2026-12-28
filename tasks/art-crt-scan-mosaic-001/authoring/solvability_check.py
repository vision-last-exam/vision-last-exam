#!/usr/bin/env python3
"""Solvability check for art-crt-scan-mosaic-001."""
import json
from pathlib import Path
import cv2
import numpy as np

def main():
    root = Path(__file__).resolve().parent.parent
    gt = json.loads((root / 'tests' / 'gt.json').read_text())
    img = cv2.imread(str(root / 'environment' / 'assets' / 'chronophotograph.png'))
    assert img is not None and img.shape[:2] == (940, 3000), img.shape if img is not None else None
    g = cv2.GaussianBlur(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), (5, 5), 0)
    counts = []
    for T in [95, 105]:
        m = (g > T).astype(np.uint8) * 255
        m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
        m = cv2.dilate(m, np.ones((25, 25), np.uint8))
        n, lab, stats, cents = cv2.connectedComponentsWithStats(m, 8)
        comps = []
        for i in range(1, n):
            x, y, w, h, a = stats[i]
            if a > 3000 and w > 25 and h > 25 and y > 70 and y < 900:
                comps.append((float(cents[i][0]), float(cents[i][1]), int(a)))
        comps.sort()
        counts.append(len(comps))
        print(f'gray threshold {T}: {len(comps)} silhouette components, centers x={[round(c[0]) for c in comps]}')
    assert counts == [11, 11], counts
    print('GT count:', gt['count'], 'tolerance:', gt['tolerance_px'])
    print('OK: 11 separate bright silhouettes are recoverable across stable thresholds')
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
