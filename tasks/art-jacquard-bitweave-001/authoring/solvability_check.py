import numpy as np
from PIL import Image
from pathlib import Path
TASK = Path(__file__).resolve().parents[1]
OUT = TASK / "authoring"
IMG = TASK / "environment" / "assets" / "jacquard.png"
import json
GT = json.loads((TASK / "tests" / "gt.json").read_text(encoding="utf-8"))["code"]
W, H = 1800, 1200
PITCH = 12
CELL_T = 3
NCOLS, NROWS = 6, 4
CELL = PITCH * CELL_T
BX0 = (W - NCOLS * CELL) // 2
BY0 = (H - NROWS * CELL) // 2
CODE = GT
img = np.asarray(Image.open(IMG).convert("L"), dtype=np.float32)
gx = np.abs(np.diff(img, axis=1))
gy = np.abs(np.diff(img, axis=0))
bits = np.zeros((NROWS, NCOLS), dtype=np.int8)
ratios = []
for r in range(NROWS):
    for c in range(NCOLS):
        y0 = BY0 + r * CELL; x0 = BX0 + c * CELL
        # gradient arrays shifted; use interior
        sx = gx[y0+3:y0+CELL-3, x0+3:x0+CELL-3].mean()
        sy = gy[y0+3:y0+CELL-3, x0+3:x0+CELL-3].mean()
        bits[r, c] = 1 if sx > sy else 0
        ratios.append(float(sx / max(sy, 1e-6) if bits[r,c]==1 else sy / max(sx, 1e-6)))
digits=[]
for c in range(NCOLS):
    v=0
    for r in range(NROWS):
        v = v*2 + int(bits[r,c])
    digits.append(str(v))
code="".join(digits)
print(json.dumps({"bits": bits.tolist(), "decoded": code, "gt": CODE, "match": code == CODE, "min_gradient_ratio": round(min(ratios), 3)}, indent=2))
if code != CODE:
    raise SystemExit(1)
# also compare true bits
