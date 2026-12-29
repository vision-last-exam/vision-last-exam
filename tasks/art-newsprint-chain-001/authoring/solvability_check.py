#!/usr/bin/env python3
"""Check that the 31 cropped real fragments and GT pairs are all present."""
import json
from pathlib import Path
from PIL import Image

def main():
    root = Path(__file__).resolve().parent.parent
    gt = json.loads((root / 'tests' / 'gt.json').read_text())
    valid = set(gt['valid_region_ids'])
    assert len(valid) == 31
    for rid in sorted(valid):
        p = root / 'environment' / 'assets' / 'regions' / f'{rid}.png'
        im = Image.open(p)
        assert im.width >= 500 and im.height >= 50, (rid, im.size)
    pairs = gt['expected_chains']
    assert len(pairs) == 7
    used = {x for pair in pairs for x in pair}
    assert len(used) == 14
    print('OK: 31 real cropped fragments present; 7 ordered head->tail GT pairs use 14 unique IDs; no layout coordinates supplied')
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
