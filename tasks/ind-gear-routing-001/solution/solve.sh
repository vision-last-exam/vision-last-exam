#!/bin/bash
set -eu
python3 -I - <<'PYTHON'
from PIL import Image
from pathlib import Path
import numpy as np
import json,itertools

def read(path):
    pixels = np.asarray(Image.open(path))
    result = []
    for i in range(8):
        x,y = 240*(i%4),240*(i//4)
        block = pixels[y:y+240,x:x+240]
        v,u = np.where(block[:,:,0]>215)
        result.append(np.rad2deg(np.arctan2(v.mean()-120,u.mean()-120)) if len(u)>40 else np.nan)
    return result

angles = np.array([read(p) for p in sorted(Path('/workspace/assets').glob('frame*.png'))])
steps = (np.diff(angles,axis=0)+180)%360-180
ratios = [-1.5,-.75,.5,1.25]
result = []
for block in np.split(steps,4):
    cost = np.empty((4,4,4))
    for i,j,k in itertools.product(range(4),repeat=3):
        e = block[:,i+4]-ratios[k]*block[:,j]
        e = e[np.isfinite(e)]
        cost[i,j,k] = np.mean(np.minimum(e**2,900)) if len(e) else 0
    permutations = list(itertools.permutations(range(4)))
    candidates = sorted((sum(cost[i,j[i],k[i]] for i in range(4)),j,k)
                        for j in permutations for k in permutations)
    print("Best and next residual",candidates[0][0],candidates[1][0])
    _,j,k = candidates[0]
    result.append([[j[i]+1,ratios[k[i]]] for i in range(4)])
Path('/workspace/answer.json').write_text(json.dumps(result))
PYTHON
