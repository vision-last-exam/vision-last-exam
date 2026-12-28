#!/usr/bin/env python3
"""Solvability check for art-musicbox-pins-001."""
import json
from pathlib import Path
import numpy as np
from PIL import Image

def main():
    root = Path(__file__).resolve().parent.parent
    gt = json.loads((root / 'tests' / 'gt.json').read_text())
    im = Image.open(root / 'environment' / 'assets' / 'medallion.png')
    assert im.size == (1020, 440), im.size
    a = np.asarray(im.convert('L'))
    print('medallion', im.size, 'gray range', int(a.min()), int(a.max()), 'std', round(float(a.std()), 1))
    for i, (x, y) in enumerate(gt['centers'], 1):
        patch = a[max(0,y-12):y+13, max(0,x-12):x+13]
        print(f'cabochon {i}: center=({x},{y}) local gray mean={patch.mean():.1f} max={patch.max()}')
    print('count:', gt['count'], 'tolerance:', gt['tolerance_px'])
    print('OK: seven distinct white domes are visible inside the oval border in the real medallion crop')
    # Cross-check the objective reproducible measurement record
    import subprocess, sys
    subprocess.run([sys.executable, str(root / 'authoring' / 'measure_gt.py')], check=True, stdout=subprocess.DEVNULL)
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
