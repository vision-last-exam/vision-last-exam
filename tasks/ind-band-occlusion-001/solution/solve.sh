#!/bin/bash
set -eu
python3 -I - <<'PYTHON'
import numpy as np
from PIL import Image
from pathlib import Path
import json
assets = Path('/workspace/assets')
answer = []
for index in range(6):
    views = [np.asarray(Image.open(p),float) for p in sorted(assets.glob(f'rack{index}_*.png'))]
    for row in range(4):
        y = 150+134*row
        colors = {}
        for im in views:
            key = im[43,68:828:69][:12]
            # Find visible stripes via exact flat runs at the shoulder height.
            line = im[y-24]
            for digit,ref in enumerate(key):
                xs = np.flatnonzero(np.all(line==ref,axis=1))
                for run in np.split(xs,np.flatnonzero(np.diff(xs)>1)+1):
                    if 12 < len(run) < 45:
                        colors[int(run.mean())] = digit
        digits = [colors[u] for u in sorted(colors)]
        if digits[0]>=10:
            digits.reverse()
        a,b,c,m,t = digits
        answer.append([(100*a+10*b+c)*10**m,5 if t==10 else 10])

Path('/workspace/answer.json').write_text(json.dumps(answer))
PYTHON
