"""Replay the task assets and reference values from the cited source files."""
import csv
import io
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image

root = Path(__file__).resolve().parents[1]
prov = json.loads((root / 'authoring/provenance.json').read_text())['sources']
gt = json.loads((root / 'tests/gt.json').read_text())
src = Path(sys.argv[1])


def test_image(name, expected):
    with Image.open(root / 'environment/assets' / name) as im:
        np.testing.assert_array_equal(np.asarray(im), expected, err_msg=name)


import random
import tifffile
from scipy.ndimage import map_coordinates, maximum_filter

subjects = ['S05', 'S33', 'S60', 'S66', 'S67', 'S02', 'S03', 'S44']
randomizer = random.Random(2571)
randomizer.shuffle(subjects)
tiles = list(range(1, 9))
randomizer.shuffle(tiles)
v, u = np.mgrid[-192:193, -192:193]
inside = u*u + v*v <= 192**2
for i, (subject, j) in enumerate(zip(subjects, tiles), 1):
    key = f'F{i}'
    assert prov[key]['sample'] == subject
    def lane(stem):
        return tifffile.imread(src / subject / (stem+'.tif'))[:, :, 0]
    ck = lane('Cytokeratin-14-FITC')
    test_image(key+'.png', np.dstack([ck, lane('CD45-PE'), lane('CD4-PE')]))
    x, y = randomizer.randint(221, 290), randomizer.randint(221, 290)
    angle, scale = randomizer.randrange(360), randomizer.randint(83, 113)
    z = (u+1j*v) * (scale/100) * np.exp(1j*np.deg2rad(angle)) + (x+1j*y)
    tile = np.zeros((512, 512, 3), dtype=np.uint8)
    for channel, stem in enumerate(('CD3-PE', 'CD8-PE')):
        pixels = map_coordinates(lane(stem), [z.imag, z.real], order=1)
        tile[64:449, 64:449, channel] = pixels * inside
    test_image(f'T{j}.png', tile)
    weights = np.maximum(tile[64:449, 64:449, 0].astype(int)-100, 0)
    nearest = np.floor(np.stack([z.imag, z.real]) + 0.5).astype(int)
    near = maximum_filter(ck, 17)[tuple(nearest[:, inside])] >= 100
    total, part = weights.sum(), weights[inside][near].sum()
    assert total == prov[key]['denominator'] and part == prov[key]['numerator']
    assert gt[key] == [f'T{j}', angle, scale, x, y, round(100*part/total)]
print("All source checks passed")
