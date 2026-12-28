#!/usr/bin/env python3
"""Solvability check for phys-thinfilm-code-001: recover GT from asset+model only."""
import json
from pathlib import Path
import numpy as np
from PIL import Image

def rgb2lab(rgb):
    a = rgb.astype(np.float64) / 255.0
    a = np.where(a > 0.04045, ((a + 0.055) / 1.055) ** 2.4, a / 12.92)
    M = np.array([[0.412453, 0.357580, 0.180423],
                  [0.212671, 0.715160, 0.072169],
                  [0.019334, 0.119193, 0.950227]])
    xyz = (a @ M.T) / np.array([0.95047, 1.0, 1.08883])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16.0 / 116.0)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)

def main():
    root = Path(__file__).resolve().parent.parent
    gt = json.loads((root / 'tests' / 'gt.json').read_text())
    img = np.array(Image.open(root / 'environment' / 'assets' / 'bf_interference.png').convert('RGB'))
    model = np.loadtxt(root / 'environment' / 'assets' / 'NaCl-Ge-Model.txt')
    assert img.shape == (1024, 1024, 3) and model.shape == (401, 3)
    model_ab = rgb2lab(model.astype(np.uint8))[:, 1:3]
    pred = []
    for (x, y), expected in zip(gt['coords'], gt['thickness_nm']):
        lab = rgb2lab(img[y, x].reshape(1, 1, 3))[0, 0]
        d = np.sqrt(((model_ab - lab[1:3]) ** 2).sum(axis=1))
        idx = int(np.argmin(d))
        pred.append(idx)
        print(f'pixel ({x},{y}) RGB={tuple(int(v) for v in img[y,x])} -> {idx} nm (GT {expected})')
    print('predicted:', pred, 'GT:', gt['thickness_nm'], 'tolerance:', gt['tolerance_nm'])
    assert pred == gt['thickness_nm'], pred
    print('OK: thickness values recover exactly from committed real image + model')
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
