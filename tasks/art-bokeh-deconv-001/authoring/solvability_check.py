#!/usr/bin/env python3
"""Solvability check for art-bokeh-deconv-001: measure real pattern repeat."""
import json
from pathlib import Path
import cv2
import numpy as np

def main():
    root = Path(__file__).resolve().parent.parent
    gt = json.loads((root / 'tests' / 'gt.json').read_text())
    img = cv2.imread(str(root / 'environment' / 'assets' / 'textile.png'))
    assert img is not None and img.shape[:2] == (2341, 3400), img.shape if img is not None else None
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    cx, cy = 914, 1155
    tpl = g[cy-130:cy+130, cx-130:cx+130]
    res = cv2.matchTemplate(g, tpl, cv2.TM_CCOEFF_NORMED)
    # Look for the best match at least 800 px to the right of the first motif
    sub = res[:, cx-130+800:cx-130+2400]
    iy, ix = np.unravel_index(np.argmax(sub), sub.shape)
    x2 = ix + (cx-130+800) + 130
    y2 = iy + 130
    dx = x2 - cx
    score = float(sub[iy, ix])
    print(f'matched motif centers: ({cx},{cy}) -> ({x2},{y2}), dx={dx}, score={score:.3f}')
    print('GT repeat_dx:', gt['repeat_dx'], 'tolerance:', gt['tolerance_px'])
    assert abs(dx - gt['repeat_dx']) <= gt['tolerance_px'], dx
    print('OK: horizontal repeat period recovered from real textile image')
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
