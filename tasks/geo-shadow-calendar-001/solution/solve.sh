#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
"${VLE_PYTHON:-python3}" -B - "${VLE_WORKSPACE_DIR:-/workspace}" <<'PYTHON'
import sys, json
from pathlib import Path
from PIL import Image
import numpy as np
from recover import dates,solve
work=Path(sys.argv[1])
# Measurements in recover.py use the native view coordinates.
with Image.open(work/'A.png') as ref:
    assert ref.size==(1440,960)
with Image.open(work/'B.png') as target:
    assert target.size==(2816,1584)
    patch=np.asarray(target.crop((900,20,1070,160)).convert("RGB"),dtype=float)
r,g,b=np.moveaxis(patch,2,0)
green=float(np.median((2*g-r-b)/np.maximum(r+g+b,1)))
# The two branches have very similar illumination. Dense foliage favours the
# declining branch here. This is a site-specific seasonal judgment.
branches=dates(solve()[2:6])
print('Seasonal candidates',branches,'tree index',green)
answer=branches[1 if green>0.05 else 0]
(work/'answer.json').write_text(json.dumps({'timestamp':answer})+'\n')
PYTHON
