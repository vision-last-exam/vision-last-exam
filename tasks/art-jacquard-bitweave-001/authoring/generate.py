import numpy as np
from PIL import Image
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "environment" / "assets"
OUT.mkdir(parents=True, exist_ok=True)
W, H = 1800, 1200
PITCH = 12
CELL_T = 3
NCOLS, NROWS = 6, 4
CELL = PITCH * CELL_T
BX0 = (W - NCOLS * CELL) // 2
BY0 = (H - NROWS * CELL) // 2
CODE = "729451"

bits = np.zeros((NROWS, NCOLS), dtype=np.int8)
for c, ch in enumerate(CODE):
    v = int(ch)
    for r in range(4):
        bits[r, c] = (v >> (3 - r)) & 1

rng = np.random.default_rng(2026122706)
yy, xx = np.mgrid[0:H, 0:W]
ix = xx // PITCH
iy = yy // PITCH
n_warp = int(np.ceil(W / PITCH)) + 1
n_weft = int(np.ceil(H / PITCH)) + 1

warp_over = ((ix + iy) % 2 == 0)
bi0 = BX0 // PITCH
bj0 = BY0 // PITCH
for r in range(NROWS):
    for c in range(NCOLS):
        bit = int(bits[r, c])
        i_lo = bi0 + c * CELL_T
        i_hi = i_lo + CELL_T
        j_lo = bj0 + r * CELL_T
        j_hi = j_lo + CELL_T
        m = (ix >= i_lo) & (ix < i_hi) & (iy >= j_lo) & (iy < j_hi)
        warp_over[m] = bool(bit == 1)

u = (xx % PITCH + 0.5) / PITCH
v = (yy % PITCH + 0.5) / PITCH

base = np.array([46.0, 106.0, 98.0], dtype=np.float32)
warp_tint = base[None, :] + rng.normal(0, 3.5, (n_warp, 3)).astype(np.float32)
weft_tint = base[None, :] + rng.normal(0, 3.5, (n_weft, 3)).astype(np.float32)

shade_w = 0.68 + 0.32 * np.exp(-((u - 0.5) / 0.30) ** 2)
shade_w = shade_w * (0.94 + 0.06 * np.sin(np.pi * v))
shade_f = 0.68 + 0.32 * np.exp(-((v - 0.5) / 0.30) ** 2)
shade_f = shade_f * (0.94 + 0.06 * np.sin(np.pi * u))

col_w = warp_tint[ix]
col_f = weft_tint[iy]
img = np.where(warp_over[..., None], col_w * shade_w[..., None], col_f * shade_f[..., None])

fib_w = 1.0 + 0.035 * np.sin(xx * 1.9 + yy * 0.11) * warp_over
fib_f = 1.0 + 0.035 * np.sin(yy * 1.9 + xx * 0.11) * (~warp_over)
img = img * (fib_w + fib_f)[..., None]
macro = 1.0 + 0.045 * np.sin(xx / 170.0 + 0.6) + 0.035 * np.cos(yy / 140.0) + 0.02 * np.sin((xx + yy) / 95.0)
img = img * macro[..., None]
img += rng.normal(0, 1.5, (H, W, 1)).astype(np.float32)
img = np.clip(img, 0, 255).astype(np.uint8)
out = OUT / "jacquard.png"
Image.fromarray(img, "RGB").save(out, optimize=True)
print("saved", out, out.stat().st_size, "block", BX0, BY0, NCOLS * CELL, NROWS * CELL)
print("bits\n", bits)
print("code", CODE)
