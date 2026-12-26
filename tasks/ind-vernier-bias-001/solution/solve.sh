#!/bin/bash
set -eu
python3 -I - <<'PYTHON'
import numpy as np
from PIL import Image
from pathlib import Path
import json
assets = Path('/workspace/assets')
def intercept(im, rows):
    # Estimate the common scale direction from the slanted graduations.
    fits = []
    for y in rows:
        loc = np.flatnonzero(im[y]<90)
        runs = np.split(loc,np.flatnonzero(np.diff(loc)>1)+1)
        fits.append([run.mean() for run in runs if 0<len(run)<6])
    assert len(set(map(len,fits)))==1
    return np.polyfit(np.array(rows)-160,np.array(fits),1)[1]

def reading(path):
    im = np.asarray(Image.open(path).convert('L'))
    upper = intercept(im,range(127,156))
    lower = intercept(im,range(165,198))
    zero = upper[np.argmin(abs(upper-80))]
    pitch = np.median(np.diff(upper))
    # Refine pitch over many divisions, excluding clipped edge marks.
    middle = upper[2:-2]
    pitch,origin = np.polyfit(np.rint((middle-zero)/pitch),middle,1)
    start = np.mean(lower-.95*pitch*np.arange(21))
    return round(float(20*(start-origin)/pitch))

answer = []
for group in range(4):
    readings = [reading(p) for p in sorted(assets.glob(f'jaw{group}_*.png'))]
    answer.append([v-readings[0] for v in readings[1:]])

Path('/workspace/answer.json').write_text(json.dumps(answer))
PYTHON
