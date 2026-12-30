"""Geometry and disclosure checks. Run from task root with python -B."""
import itertools
import json
from pathlib import Path
import sys

from PIL import Image

sys.path.insert(0, 'solution')
import weave
from info import media

assets = Path('environment/assets')
items = sorted(assets.iterdir())
assert len(items) == 44
print(sum(p.stat().st_size for p in items), 'bytes')
positions = []
tags = set()
for path in items:
    if path.suffix == '.mp4':
        obj = media(path)
        tags.add(str((obj['format_tags'], obj['stream_tags'])))
    else:
        assert path.suffix == '.webp'
        img = Image.open(path)
        assert img.size == (780, 421)
        assert not set(img.info).intersection({'xmp', 'exif', 'icc_profile'})
for k, (i, u, v) in weave.NOTES['feed'].items():
    img = next(itertools.islice(weave.stream(assets/(k+'.mp4')), i, i+1))
    x, _, w, *_ = weave.fell(img)
    positions.append(abs(u-x-w/2))
print('minimum feed offset', min(positions))
print('tags', tags)
for k, (_, _, y, a, b) in sorted(weave.NOTES['bend'].items()):
    vals = [(y+i-a-j)/(b+l-a-j) for i, j, l in itertools.product([-2,2], repeat=3)]
    print(k, round(min(vals), 3), round(max(vals), 3))
