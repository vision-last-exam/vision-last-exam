#!/usr/bin/env python3
"""Reproducible objective GT measurement for art-musicbox-pins-001.

Procedure (fixed parameters, no manual clicks):
1. Load the committed 1020x440 medallion crop.
2. Convert to OpenCV HSV (8-bit) and retain white/cream dome pixels by
   V > 160 and S < 50.
3. Restrict to the oval medallion ROI: ellipse centered (520,230) with
   semi-axes (450,175) in the 1020x440 image.
4. Morphological opening (7x7) then closing (5x5).
5. Connected components (8-connectivity), keep components with area > 600 px.
6. The procedure yields exactly 7 components; each reported center is the
   component centroid mapped to integer pixel coordinates, ordered by x.

Outputs: authoring/gt_measurement.json raw table + authoring/evidence/gt_detection.jpg
overlay; updates nothing outside authoring/evidence.
"""
import json
from pathlib import Path
import cv2
import numpy as np

def main():
    root = Path(__file__).resolve().parent.parent
    img = cv2.imread(str(root / 'environment' / 'assets' / 'medallion.png'))
    assert img is not None and img.shape[:2] == (440, 1020), img.shape if img is not None else None
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    H, W = img.shape[:2]
    Y, X = np.mgrid[0:H, 0:W]
    oval = (((X - 520) / 450.0) ** 2 + ((Y - 230) / 175.0) ** 2 <= 1).astype(np.uint8) * 255
    m = ((hsv[:, :, 2] > 160) & (hsv[:, :, 1] < 50)).astype(np.uint8) * 255
    m = cv2.bitwise_and(m, oval)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((7, 7), np.uint8))
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    n, lab, stats, cents = cv2.connectedComponentsWithStats(m, 8)
    comps = []
    for i in range(1, n):
        x, y, w, h, a = stats[i]
        if a > 600:
            cnts, _ = cv2.findContours((lab == i).astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            per = cv2.arcLength(cnts[0], True) if cnts else 1.0
            circ = 4.0 * np.pi * a / (per * per) if per > 0 else 0.0
            comps.append({
                'centroid_xy': [int(round(float(cents[i][0]))), int(round(float(cents[i][1])))],
                'bbox_xywh': [int(x), int(y), int(w), int(h)],
                'area_px': int(a),
                'circularity': round(float(circ), 4),
            })
    comps.sort(key=lambda c: (c['centroid_xy'][0], c['centroid_xy'][1]))
    assert len(comps) == 7, len(comps)
    centers = [c['centroid_xy'] for c in comps]
    out = {
        'task': 'vle/art-musicbox-pins-001',
        'method': 'HSV V>160 & S<50; ellipse ROI center=(520,230) axes=(450,175); open 7x7; close 5x5; components area>600; 8-connectivity; centroid; sorted by x',
        'component_count': len(comps),
        'centers': centers,
        'components': comps,
    }
    (root / 'authoring' / 'gt_measurement.json').write_text(json.dumps(out, indent=2) + '\n')
    vis = img.copy()
    for i, (cx, cy) in enumerate(centers, 1):
        cv2.circle(vis, (cx, cy), 22, (0, 0, 255), 2)
        cv2.putText(vis, str(i), (cx + 24, cy), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)
    ev = root / 'authoring' / 'evidence' / 'gt_detection.jpg'
    ev.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(ev), vis)
    print(json.dumps(out, indent=2))
    print('saved', root / 'authoring' / 'gt_measurement.json', ev)

if __name__ == '__main__':
    raise SystemExit(main())
