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


import zipfile

records = {r['isic_id']: r for r in csv.DictReader(open(sys.argv[2]), delimiter=';')}
y, x = np.indices((448, 448)) - 223.5
r2 = x*x + y*y
inner = r2 <= 124**2
with zipfile.ZipFile(src) as z:
    for field, (tile, turns, label) in gt.items():
        stem = prov[field]['isic_id']
        row = records[stem]
        assert all(row[k] == v for k, v in prov[field].items())
        assert row['site'] == 'sole' and row['diagnosis'] == 'MEL'
        n = int(row['num_rated'])
        ridge, furrow = int(row['par_ridge_count']), int(row['par_furrows_count'])
        assert n >= 33
        assert (ridge*3 >= 2*n and furrow*6 <= n) if label else ridge*6 <= n
        original = Image.open(io.BytesIO(z.read('images/' + stem + '.jpg'))).convert('RGB')
        crop = np.array(original.crop((76, 1, 524, 449)))
        green = crop[:, :, 1][inner].astype(float)
        a, b = np.percentile(green, [1, 99])
        tile_image = np.full((448, 448), 128, dtype=np.uint8)
        tile_image[inner] = np.rint(255*(green-a)/(b-a)).clip(0, 255)
        crop[r2 < 140**2] = 128
        test_image(field+'.png', crop)
        test_image(tile+'.png', np.rot90(tile_image, turns))
print("All source checks passed")
