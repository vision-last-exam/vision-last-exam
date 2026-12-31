"""Forward model for flat-fielded, parallel-beam inspection of a ball array."""
import json
from pathlib import Path

import numpy as np
from PIL import Image

root = Path(__file__).resolve().parents[1]
rng = np.random.default_rng(815792)
n = 24
missing = np.argwhere(rng.random((n, n, n)) < 0.11)
rng.shuffle(missing)
(root / 'tests/gt.json').write_text(json.dumps({'missing': missing.tolist()}) + '\n')
all_sites = np.indices((n, n, n)).reshape(3, -1).T
present = np.ones((n, n, n), bool)
present[tuple(missing.T)] = False
sites = all_sites[present.ravel()]
y, x = np.mgrid[-7:8, -7:8]

names = ['xy', 'xz', 'yz', *rng.permutation(list('abcd'))]
for name, view in zip(names, [(0, 1), (0, 2), (1, 2), (1, 1), (-1, 1), (1, -1), (-1, -1)]):
    if name in ('xy', 'xz', 'yz'):
        uv = sites[:, view]
        d2 = x*x + y*y
    else:
        uv = sites[:, :2] + sites[:, 2:] * view
        d2 = x*x + y*y - (view[0]*x + view[1]*y)**2 / 3
    chord = np.sqrt(np.maximum(0, 1-d2/4.25**2))
    count = np.zeros((47, 47), int)
    offset = np.where(np.array(view) < 0, 23, 0)
    np.add.at(count, tuple((uv+offset).T), 1)
    image = np.zeros((768, 768))
    for u, v in np.argwhere(count):
        if name in ('xy', 'xz', 'yz'):
            cx, cy = 200+16*u, 200+16*v
        else:
            cx, cy = 16+16*u, 16+16*v
        image[cy-7:cy+8, cx-7:cx+8] = count[u, v]*chord
    raw = 240*np.exp(-0.06*image) + rng.uniform(-0.8, 0.8, image.shape)
    Image.fromarray(np.rint(raw).astype('uint8')).save(root/f'environment/assets/images/{name}.png')
