import numpy as np
from PIL import Image
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "environment" / "assets"
OUT.mkdir(parents=True, exist_ok=True)

W, H = 1800, 1200
P = 8.0
CODE = "390847"
CELL = 32
COLS, ROWS = 23, 5
X0B = (W - COLS * CELL) // 2
Y0B = (H - ROWS * CELL) // 2

FONT = {
    "0": ["111", "101", "101", "101", "111"],
    "1": ["010", "110", "010", "010", "111"],
    "2": ["111", "001", "111", "100", "111"],
    "3": ["111", "001", "111", "001", "111"],
    "4": ["101", "101", "111", "001", "001"],
    "5": ["111", "100", "111", "001", "111"],
    "6": ["111", "100", "111", "101", "111"],
    "7": ["111", "001", "010", "010", "010"],
    "8": ["111", "101", "111", "101", "111"],
    "9": ["111", "101", "111", "001", "111"],
}

bits = np.zeros((ROWS, COLS), dtype=np.int8)
for d_i, ch in enumerate(CODE):
    pat = FONT[ch]
    c0 = d_i * 4
    for r in range(5):
        for c in range(3):
            bits[r, c0 + c] = 1 if pat[r][c] == "1" else 0

rng = np.random.default_rng(2026122702)
yy, xx = np.mgrid[0:H, 0:W]
X = (xx + 0.5).astype(np.float32)
Y = (yy + 0.5).astype(np.float32)

paper = np.zeros((H, W, 3), dtype=np.float32)
paper[..., 0] = 246.0
paper[..., 1] = 240.0
paper[..., 2] = 226.0
mott = 1.0 + 0.008 * np.sin(X / 137.0) * np.cos(Y / 173.0) + 0.006 * np.sin((X + Y) / 91.0)
paper *= mott[..., None]

covC = np.full((H, W), 0.08, dtype=np.float32)
covM = np.full((H, W), 0.05, dtype=np.float32)
covY = np.full((H, W), 0.10, dtype=np.float32)
covK = np.zeros((H, W), dtype=np.float32)


def disk(cx, cy, r):
    return (X - cx) ** 2 + (Y - cy) ** 2 <= r * r


m1 = disk(430, 380, 255)
covC[m1] = 0.68
covM[m1] = 0.10
covY[m1] = 0.08
m2 = disk(1375, 335, 225)
covC[m2] = 0.07
covM[m2] = 0.64
covY[m2] = 0.11
m3 = (X >= 1180) & (X < 1600) & (Y >= 790) & (Y < 1090)
covC[m3] = 0.04
covM[m3] = 0.12
covY[m3] = 0.58
m4 = (X >= 330) & (X < 370) & (Y >= 560) & (Y < 1120)
covC[m4] = 0.55
covM[m4] = 0.35
covY[m4] = 0.10
mK1 = (X >= 330) & (X < 470) & (Y >= 1000) & (Y < 1035)
mK2 = (X >= 1400) & (X < 1540) & (Y >= 960) & (Y < 990)
covK[mK1] = 0.62
covK[mK2] = 0.62

PX0, PX1, PY0, PY1 = 280, 1520, 440, 760
panel = (X >= PX0) & (X < PX1) & (Y >= PY0) & (Y < PY1)
covC[panel] = 0.20
covM[panel] = 0.12
covY[panel] = 0.28
covK[panel] = 0.0
border = (((X >= PX0 - 8) & (X < PX1 + 8) & (Y >= PY0 - 8) & (Y < PY1 + 8)) & ~panel)
covK[border] = 0.66

angY = np.zeros((H, W), dtype=np.float32)
bx0, bx1, by0, by1 = X0B, X0B + COLS * CELL, Y0B, Y0B + ROWS * CELL
in_block = (X >= bx0) & (X < bx1) & (Y >= by0) & (Y < by1)
cell_col = np.clip(((X - bx0) // CELL).astype(int), 0, COLS - 1)
cell_row = np.clip(((Y - by0) // CELL).astype(int), 0, ROWS - 1)
angY[in_block] = np.where(bits[cell_row[in_block], cell_col[in_block]] == 1, 30.0, 0.0)


def halftone(cov, angle_deg):
    th = np.deg2rad(angle_deg)
    u = (X * np.cos(th) + Y * np.sin(th)) / P
    v = (-X * np.sin(th) + Y * np.cos(th)) / P
    du = u - np.round(u)
    dv = v - np.round(v)
    dist = np.sqrt(du * du + dv * dv) * P
    r = P * np.sqrt(np.maximum(cov, 0.0) / np.pi)
    return np.clip((r - dist) / 0.85 + 0.5, 0.0, 1.0).astype(np.float32)


Cmask = halftone(covC, 15.0)
Mmask = halftone(covM, 75.0)
Kmask = halftone(covK, 45.0)
Ymask = halftone(covY, angY)

R = paper[..., 0] * (1 - 0.88 * Cmask) * (1 - 0.85 * Kmask)
G = paper[..., 1] * (1 - 0.85 * Mmask) * (1 - 0.85 * Kmask)
B = paper[..., 2] * (1 - 0.88 * Ymask) * (1 - 0.85 * Kmask)
img = np.stack([R, G, B], axis=-1)
img += rng.normal(0, 1.8, (H, W, 1)).astype(np.float32)
img = np.clip(img, 0, 255).astype(np.uint8)
out = OUT / "poster.png"
Image.fromarray(img, "RGB").save(out, optimize=True)
print(f"saved {out} ({out.stat().st_size} bytes); code={CODE}")