"""Eliminate impossible configurations directly from measured ray counts."""
from itertools import permutations
from pathlib import Path
import json
import sys

import numpy as np
from PIL import Image


def counts(path, axis):
    im = np.array(Image.open(path), dtype=float)
    centers = 200 + 16*np.arange(24) if axis else 16 + 16*np.arange(47)
    pixels = im[np.ix_(centers, centers)].T
    k = np.rint(-np.log(pixels/240)/0.06).astype(int)
    assert np.max(abs(pixels-240*np.exp(-0.06*k))) <= 1.301
    return k.ravel()


def propagate(rays, observed):
    # -1 is undecided, 1 is missing, 0 is present
    state = np.full(rays.shape[1], -1, dtype=int)
    while True:
        before = (state < 0).sum()
        for line, remaining in zip(rays, observed):
            size = len(remaining)
            need = remaining - np.bincount(line[state == 1], minlength=size)
            free = np.bincount(line[state < 0], minlength=size)
            if np.any((need < 0) | (need > free)):
                return None
            fixed = (state < 0) & ((need[line] == 0) | (need[line] == free[line]))
            state[fixed] = (need[line[fixed]] > 0)
        if (state < 0).sum() == before:
            return state


def solve(folder):
    x, y, z = xyz = np.indices((24,)*3).reshape(3, -1)
    rays = [24*x+y, 24*x+z, 24*y+z]
    for u in (x+z, x+23-z):
        for v in (y+z, y+23-z):
            rays.append(47*u+v)
    total = [np.bincount(r, minlength=24**2 if i < 3 else 47**2) for i, r in enumerate(rays)]
    observed = [counts(folder/(s+'.png'), len(s)==2) for s in ['xy','xz','yz','a','b','c','d']]
    found = []
    for order in permutations(range(3,7)):
        missing = [n-observed[i] for i,n in zip((0,1,2,*order),total)]
        state = propagate(np.array(rays), missing)
        if state is not None:
            print('consistent so far:', order, 'undecided:', (state<0).sum())
            assert np.min(state) >= 0
            found.append(xyz[:,state==1].T.tolist())
    assert len(found) == 1
    return {'missing':found[0]}


if __name__ == '__main__':
    workspace = Path(sys.argv[1])
    (workspace/'answer.json').write_text(json.dumps(solve(workspace/'images'))+'\n')
