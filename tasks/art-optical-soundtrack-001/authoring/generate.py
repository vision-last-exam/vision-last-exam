import numpy as np
from PIL import Image
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "environment" / "assets"
OUT.mkdir(parents=True, exist_ok=True)

W, H = 3200, 1000
X0, X1 = 260, 2852
TRACK_Y0, TRACK_Y1 = 240, 760
YC = 500.0
AMP = 95.0
PX_PER_SEC = 3600.0
WIN_DUR = 0.10
GAP = 0.02
CODE = "583127"
FREQS = [70, 95, 125, 160, 200, 245, 295, 350, 410, 475]
DIGIT_TO_FREQ = {d: FREQS[d] for d in range(10)}
T_STARTS = [GAP + i * (WIN_DUR + GAP) for i in range(6)]

rng = np.random.default_rng(2026122701)

img = np.zeros((H, W, 3), dtype=np.float32)
base = np.array([58.0, 52.0, 45.0], dtype=np.float32)
img[:] = base
img += rng.normal(0, 4.0, (H, W, 1))

yy, xx = np.mgrid[0:H, 0:W]


def rounded_rect_mask(x0, x1, y0, y1, r):
    cx = np.clip(xx + 0.5, x0 + r, x1 - r)
    cy = np.clip(yy + 0.5, y0 + r, y1 - r)
    dist = np.sqrt((xx + 0.5 - cx) ** 2 + (yy + 0.5 - cy) ** 2)
    inside = (xx + 0.5 >= x0) & (xx + 0.5 <= x1) & (yy + 0.5 >= y0) & (yy + 0.5 <= y1)
    return inside & (dist <= r)


hole_val = np.array([228.0, 222.0, 206.0], dtype=np.float32)
for xs in range(120, W - 100, 80):
    for y0 in (70, 862):
        m = rounded_rect_mask(xs, xs + 42, y0, y0 + 58, 10)
        img[m] = hole_val + rng.normal(0, 3.0, (int(m.sum()), 1))

for fxp in range(260 + 216, X1, 216):
    img[:, fxp:fxp + 2] *= 0.75

track_mask = (xx >= X0) & (xx < X1) & (yy >= TRACK_Y0) & (yy < TRACK_Y1)
clear_val = np.array([238.0, 236.0, 224.0], dtype=np.float32)
img[track_mask] = clear_val + rng.normal(0, 3.0, (int(track_mask.sum()), 3))

xcent = np.arange(X0, X1, dtype=np.float64) + 0.5
t = (xcent - X0) / PX_PER_SEC
s = np.zeros_like(t)
for dch, ts in zip(CODE, T_STARTS):
    f = DIGIT_TO_FREQ[int(dch)]
    sel = (t >= ts) & (t < ts + WIN_DUR)
    s[sel] = np.sin(2 * np.pi * f * (t[sel] - ts))

yb = YC + AMP * s
ys = np.arange(TRACK_Y0, TRACK_Y1, dtype=np.float64)[:, None] + 0.5
edge = 1.25
cov_white = np.clip((yb[None, :] - ys) / edge + 0.5, 0.0, 1.0)
black_val = np.array([16.0, 16.0, 15.0], dtype=np.float32)
sub = img[TRACK_Y0:TRACK_Y1, X0:X1]
sub[:] = cov_white[..., None] * clear_val + (1.0 - cov_white[..., None]) * black_val
sub += rng.normal(0, 4.0, sub.shape)

for _ in range(18):
    x = int(rng.integers(90, W - 90))
    y0 = int(rng.integers(50, H - 200))
    y1 = min(H - 50, y0 + int(rng.integers(80, 500)))
    img[y0:y1, x:x + 1] = np.clip(img[y0:y1, x:x + 1] + rng.normal(0, 12, (y1 - y0, 1, 1)) + 6, 0, 255)
for _ in range(120):
    x = int(rng.integers(50, W - 50))
    y = int(rng.integers(50, H - 50))
    r = int(rng.integers(1, 3))
    yy0, yy1 = max(0, y - r), min(H, y + r + 1)
    xx0, xx1 = max(0, x - r), min(W, x + r + 1)
    img[yy0:yy1, xx0:xx1] *= rng.uniform(0.65, 0.9)

img = np.clip(img, 0, 255).astype(np.uint8)
out = OUT / "soundtrack_scan.png"
Image.fromarray(img, "RGB").save(out, optimize=True)
print(f"saved {out} ({out.stat().st_size} bytes); code={CODE}")