#!/bin/bash
set -eu
python3 -I - <<'PYTHON'
import numpy as np
from PIL import Image
from pathlib import Path
import json
assets = Path('/workspace/assets')
answer = []
for batch in range(4):
    eq = []
    for p in sorted(assets.glob(f'beam{batch}_*.png')):
        im = np.asarray(Image.open(p))
        coeff = []
        for color in im[45,414:700:68]:
            xs = np.where(np.all(im[200:]==color,axis=2))[1]
            # Equal visible areas give the sum of signed moment arms.
            coeff.append(float((xs-550).sum()))
        eq.append(coeff)
    A = np.asarray(eq)
    values,_,rank,_ = np.linalg.lstsq(A[:,:4],-10*A[:,4],rcond=None)
    assert rank==4 and np.allclose(A[:,:4]@np.rint(values),-10*A[:,4])
    answer.append(np.rint(values).astype(int).tolist())

Path('/workspace/answer.json').write_text(json.dumps(answer))
PYTHON
