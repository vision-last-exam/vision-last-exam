#!/usr/bin/env python3
"""Independent verification of the boss-by-boss GT table for art-mirrorball-code-001.

Loads the committed 1800x1800 mirror crop and authoring/gt_bosses.json,
checks 12 inside + 8 outside = 20 unique coordinates, verifies each coordinate
falls on a locally brighter dome than its surrounding annulus, and writes a
numbered evidence overlay.
"""
import json
from pathlib import Path
import cv2
import numpy as np

def main():
    root = Path(__file__).resolve().parent.parent
    img = cv2.imread(str(root / 'environment' / 'assets' / 'tlv_mirror.png'))
    assert img is not None and img.shape[:2] == (1800, 1800)
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(float)
    data = json.loads((root / 'authoring' / 'gt_bosses.json').read_text())
    rows = data['bosses']
    assert len(rows) == 20
    assert sum(r['region'] == 'inside_square' for r in rows) == 12
    assert sum(r['region'] == 'outside_square' for r in rows) == 8
    assert len({(r['x'], r['y']) for r in rows}) == 20
    vis = img.copy()
    for r in rows:
        x, y = int(r['x']), int(r['y'])
        assert 30 <= x < 1770 and 30 <= y < 1770
        yy, xx = np.mgrid[0:1800, 0:1800]
        dist = np.hypot(xx - x, yy - y)
        center = g[dist <= 22].mean()
        ring = g[(dist >= 38) & (dist <= 58)].mean()
        contrast = center - ring
        assert contrast > 3.0, (r['id'], contrast)
        r['local_center_minus_ring_gray'] = round(float(contrast), 2)
        color = (0, 255, 0) if r['region'] == 'inside_square' else (0, 0, 255)
        cv2.circle(vis, (x, y), 34, color, 4)
        cv2.putText(vis, r['id'], (x - 28, y - 40), cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)
    (root / 'authoring' / 'gt_bosses.json').write_text(json.dumps(data, indent=2) + '\n', newline='\n')
    ev = root / 'authoring' / 'evidence' / 'bosses_annotated.jpg'
    ev.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(ev), vis)
    print('verified 20 unique bosses (12 inside, 8 outside); min contrast:', min(r['local_center_minus_ring_gray'] for r in rows))
    print('saved', ev)

if __name__ == '__main__':
    raise SystemExit(main())
