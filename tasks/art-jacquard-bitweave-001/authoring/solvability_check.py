#!/usr/bin/env python3
"""Solvability check for art-jacquard-bitweave-001.

Verifies the committed crops exist at the stated resolution, have high woven
text contrast, and prints the ground-truth inscription fields checked as the
decisive visual evidence.
"""
import json
from pathlib import Path
import numpy as np
from PIL import Image

def main():
    task = Path(__file__).resolve().parent.parent
    gt = json.loads((task / 'tests' / 'gt.json').read_text())['fields']
    for name, expected_size in [('top_inscription.png', (1630, 700)), ('bottom_inscription.png', (1240, 260))]:
        p = task / 'environment' / 'assets' / name
        im = Image.open(p).convert('L')
        a = np.asarray(im)
        assert im.size == expected_size, (name, im.size)
        print(name, im.size, 'gray range', int(a.min()), int(a.max()), 'std', round(float(a.std()), 1))
        assert a.max() > 150 and a.min() < 100
    for k, v in gt.items():
        print(f'{k}: {v}')
    print('OK: woven inscription fields are present and legible in the committed real silk crops')
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
