#!/usr/bin/env bash
set -euo pipefail

workspace="${VLE_WORKSPACE_DIR:-/workspace}"
py_bin="${VLE_PYTHON:-python3}"
mkdir -p "$workspace"

"$py_bin" - "$workspace" <<'PY'
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

workspace = Path(sys.argv[1])
W, H = 1800, 1200
PITCH = 12
CELL = 36
NCOLS, NROWS = 6, 4
BX0 = (W - NCOLS * CELL) // 2
BY0 = (H - NROWS * CELL) // 2

img = np.asarray(Image.open(workspace / "jacquard.png").convert("L"), dtype=np.float32)
gx = np.abs(np.diff(img, axis=1))
gy = np.abs(np.diff(img, axis=0))

bits = np.zeros((NROWS, NCOLS), dtype=np.int8)
for r in range(NROWS):
    for c in range(NCOLS):
        y0 = BY0 + r * CELL
        x0 = BX0 + c * CELL
        sx = gx[y0 + 3:y0 + CELL - 3, x0 + 3:x0 + CELL - 3].mean()
        sy = gy[y0 + 3:y0 + CELL - 3, x0 + 3:x0 + CELL - 3].mean()
        bits[r, c] = 1 if sx > sy else 0

digits = []
for c in range(NCOLS):
    value = 0
    for r in range(NROWS):
        value = value * 2 + int(bits[r, c])
    if value > 9:
        raise RuntimeError(f"column {c} is not valid BCD: {value}")
    digits.append(str(value))

code = "".join(digits)
(workspace / "answer.json").write_text(json.dumps({"code": code}) + "\n", encoding="utf-8")
print("decoded code:", code)
PY