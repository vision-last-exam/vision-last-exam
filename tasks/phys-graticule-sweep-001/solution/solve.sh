#!/bin/bash
set -eu
python3 -I - <<'PYTHON'
from PIL import Image
import numpy as np
import json
from pathlib import Path

def measure(path):
    r,g,b = np.asarray(Image.open(path),float).transpose(2,0,1)
    yy,xx = np.where(r>160)
    rows, values = [], []
    for x in [-5,5]:
        for y in [-4,4]:
            mask = ((xx-480)*x>0)&((360-yy)*y>0)
            u,v = xx[mask].mean(),yy[mask].mean()
            rows.extend([[x,y,1,0,0,0,-x*u,-y*u],[0,0,0,x,y,1,-x*v,-y*v]])
            values.extend([u,v])
    H = np.append(np.linalg.solve(rows,values),1).reshape(3,3)
    v,u = np.where(g>160)
    x,y,w = np.linalg.inv(H) @ [u,v,np.ones(len(v))]
    x,y = x/w,y/w
    result = []
    for t in np.arange(-4.5,4.6,.5):
        near = abs(x-t)<.055
        result.append(float(np.polyfit(x[near]-t,y[near],2)[-1]))
    return result

paths = sorted(Path('/workspace/assets').glob('sweep*.png'))
Path('/workspace/answer.json').write_text(json.dumps(list(map(measure,paths))))
PYTHON
