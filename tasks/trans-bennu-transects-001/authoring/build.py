import json
import sys
from pathlib import Path

import cv2 as c
import numpy as np
import rasterio
from astropy.io import fits
from rasterio.windows import Window

raw = Path(sys.argv[1])
base = Path(__file__).resolve().parents[1]
root = base / "environment/assets"
root.mkdir(exist_ok=True, parents=True)
x0, y0 = 23900, 7120
with rasterio.open(raw / "bennu.tif") as ds:
    atlas = ds.read(1, window=Window(x0, y0, 1600, 1600))
    c.imwrite(str(root / "atlas.png"), atlas)
a = fits.getdata(raw / "tile.fits")
y, x, z = a[0].astype(float), a[1].astype(float), a[2].astype(float)
x = (250 * np.deg2rad(x) - 250 * np.pi + 785.4) / 0.05 - 0.5 - x0
y = (392.7 - 250 * np.deg2rad(y)) / 0.05 - 0.5 - y0


# radial height in millimeters, binned onto the equirectangular grid
def binmap(v):
    out = np.zeros((1600, 1600), float)
    for i in (0, 1):
        for j in (0, 1):
            u = np.floor(x).astype(int) + i
            w = np.floor(y).astype(int) + j
            np.add.at(out, (w, u), v * (1 - abs(x - u)) * (1 - abs(y - w)))
    return out


h = binmap(z * 1e6)
den = binmap(1)
h = np.float32(h / np.maximum(den, 1e-7) - 260000)
h = c.inpaint(h, np.uint8(den < 0.01), 3, c.INPAINT_NS)
rng = np.random.default_rng(188172)
gt = {}
fill_weights = []
for i in range(24):
    cx = rng.integers(520, 1080)
    cy = rng.integers(460, 1010)
    angle = rng.uniform(0, 360)
    q = f"P{i + 1:02}"
    t = np.deg2rad(angle)
    u, v = np.meshgrid(np.arange(-128, 129), np.arange(-24, 25))
    xx = cx + u * np.cos(t) - v * np.sin(t)
    yy = cy + u * np.sin(t) + v * np.cos(t)
    patch = c.remap(h, np.float32(xx), np.float32(yy), c.INTER_LINEAR)
    mask = c.remap(
        np.float32(den < 0.01), np.float32(xx), np.float32(yy), c.INTER_LINEAR
    )
    fill_weights.append(mask[::24].mean())
    c.imwrite(
        str(root / (q + ".png")),
        np.uint16(np.clip(np.rint(patch - np.median(patch)) + 32768, 0, 65535))[::24],
    )
    gt[q] = (
        np.array([[xx[24, 0], yy[24, 0]], [xx[24, -1], yy[24, -1]]]).round(4).tolist()
    )
(base / "tests/gt.json").write_text(json.dumps(gt, indent=2))
print("Filled weights (mean, max)", np.mean(fill_weights), max(fill_weights))
