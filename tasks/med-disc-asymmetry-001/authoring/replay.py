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


for pair, (side, *eyes) in gt.items():
    ratios = []
    for eye, expected in zip(('OD', 'OS'), eyes):
        name = f'{pair}_{eye}.jpg'
        item = prov[name]
        x, y = item['crop_xy']
        stem = item['source']
        im = Image.open(src / (stem + '.jpg'))
        buf = io.BytesIO()
        im.crop((x, y, x+1344, y+1344)).save(buf, 'JPEG', quality=97, subsampling=0)
        buf.seek(0)
        test_image(name, np.asarray(Image.open(buf)))
        readings = []
        for reader in (1, 2):
            row = []
            for part in ('disc', 'cup'):
                a = np.loadtxt(src / f'{stem}_{part}_exp{reader}.txt')[:, 1] - 1 - y
                row.extend([a.min(), a.max()])
            readings.append(row)
        np.testing.assert_allclose(readings, item['readers'])
        assert np.rint(np.mean(readings, axis=0)).tolist() == expected
        ratios.append([(d-c)/(b-a) for a, b, c, d in readings])
    high, low = ratios if side == 'OD' else ratios[::-1]
    assert min(high) - max(low) >= 0.10
    assert all(max(a) - min(a) <= 0.05 for a in ratios)
print("All source checks passed")
