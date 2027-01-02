#!/usr/bin/env python3
"""Legibility check for comm-palimpsest-undertext-001 (authoring only).

Builds an undertext image for lines L2 and L3 from the 16 supplied bands.
No reference letters are used anywhere in this script.

1. Divide every band by its local background.
2. Overtext mask: the later ink is dark at 625 nm, where the erased ink is almost transparent.
3. Seed index: log(365 nm, 445 nm) minus log(625 nm). Pixels with a strong index are
   "erased ink" seeds; pixels between two lines are "parchment" seeds.
4. Linear discriminant over all 16 bands, trained on those seeds, applied to the whole crop.

Output: legibility/L2.jpg and legibility/L3.jpg. Dark = erased ink, blue = later overtext,
red numbers = x coordinate in the supplied images.
Usage: python3 legibility.py <bands_dir> <out_dir>
"""
import glob, os, sys
import cv2
import numpy as np

src, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
files = sorted(glob.glob(os.path.join(src, "band_*.png")))
raw = {os.path.basename(f)[5:-4]: cv2.imread(f, 0).astype(np.float32) for f in files}
blur = lambda x, s: cv2.GaussianBlur(x, (0, 0), s)
flat = lambda x: x / (blur(x, 60) + 1)
uv, blue, red = (np.clip(blur(flat(raw[k]), 1.5), .05, None) for k in ("365nm", "445nm", "625nm"))
over = cv2.dilate((red < 0.78).astype(np.uint8), np.ones((3, 3))) > 0
keep = (~over).astype(np.float32)
seed = .6 * np.log(uv) + .4 * np.log(blue) - .9 * np.log(red)
seed -= blur(seed * keep, 45) / (blur(keep, 45) + 1e-3)
sd = seed[~over].std()

wide = cv2.dilate(over.astype(np.uint8), np.ones((5, 5))) > 0
X = []
for k in raw:
    x = blur(np.log(raw[k] + 3), 1.6)
    X.append(x - blur(x, 45))
X = np.stack(X, -1)
H, W = seed.shape
ink = np.zeros((H, W), bool); ink[625:680, 1050:4850] = True      # letter band of L3
bare = np.zeros((H, W), bool); bare[560:600, 1050:4850] = True    # gap between L2 and L3
P, N = X[ink & ~wide & (seed < -2 * sd)], X[bare & ~wide & (abs(seed) < 1.2 * sd)]
S = (np.cov(P.T) + np.cov(N.T)) / 2
w = np.linalg.solve(S + np.eye(len(raw)) * np.trace(S) / len(raw) * .02, P.mean(0) - N.mean(0))
y = blur(X @ w, 1.5)
y -= blur(y * keep, 60) / (blur(keep, 60) + 1e-3)
g = 255 - np.clip((y / y[~over].std() + 1.5) / 4.5 * 255, 0, 255)
img = np.dstack([g] * 3)
img[over] = img[over] * .35 + np.array([235, 205, 150]) * .65
img = img.astype(np.uint8)

for name, (y0, y1, x0) in {"L2": (300, 550, 40), "L3": (515, 765, 40)}.items():
    rows = []
    for i in range(6):
        l = x0 + i * 800
        o = cv2.resize(img[y0:y1, l:l + 840], (1512, 450), interpolation=cv2.INTER_CUBIC)
        for x in range((l // 100 + 1) * 100, l + 840, 100):
            cv2.putText(o, str(x), (int((x - l) * 1.8), 14), 0, .5, (0, 0, 255), 1)
        rows += [o, np.zeros((6, 1512, 3), np.uint8)]
    cv2.imwrite(os.path.join(out, f"{name}.jpg"), np.vstack(rows[:-1]), [cv2.IMWRITE_JPEG_QUALITY, 88])
band = {"L2": slice(395, 475), "L3": slice(610, 690)}
print("share of the letter band under the overtext:", {k: round(float(over[r, 260:4830].mean()), 3) for k, r in band.items()})
