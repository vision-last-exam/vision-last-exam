#!/usr/bin/env bash
set -euo pipefail

workspace="${VLE_WORKSPACE_DIR:-/workspace}"
py_bin="${VLE_PYTHON:-python3}"
mkdir -p "$workspace"

"$py_bin" - "$workspace" <<'PY'
import json
import sys
from pathlib import Path

import cv2
import numpy as np

workspace = Path(sys.argv[1])
W, H = 800, 600
CW, CH = 640, 480
SX0, SY0 = 80.0, 60.0
CX, CY = 400.0, 300.0
K1 = -0.10
RN = 400.0
BAND_H = CH // 10

FONT3x5 = {
    "0": ["111", "101", "101", "101", "111"], "1": ["010", "110", "010", "010", "111"],
    "2": ["111", "001", "111", "100", "111"], "3": ["111", "001", "111", "001", "111"],
    "4": ["101", "101", "111", "001", "001"], "5": ["111", "100", "111", "001", "111"],
    "6": ["111", "100", "111", "101", "111"], "7": ["111", "001", "010", "010", "010"],
    "8": ["111", "101", "111", "101", "111"], "9": ["111", "101", "111", "001", "111"],
    "A": ["010", "101", "111", "101", "101"], "B": ["110", "101", "110", "101", "110"],
    "C": ["011", "100", "100", "100", "011"], "D": ["110", "101", "101", "101", "110"],
    "E": ["111", "100", "110", "100", "111"], "F": ["111", "100", "110", "100", "100"],
    "G": ["011", "100", "101", "101", "011"], "H": ["101", "101", "111", "101", "101"],
    "I": ["111", "010", "010", "010", "111"], "J": ["001", "001", "001", "101", "010"],
    "K": ["101", "101", "110", "101", "101"], "L": ["100", "100", "100", "100", "111"],
    "M": ["101", "111", "111", "101", "101"], "N": ["101", "111", "111", "111", "101"],
    "O": ["010", "101", "101", "101", "010"], "P": ["110", "101", "110", "100", "100"],
    "Q": ["010", "101", "101", "111", "011"], "R": ["110", "101", "110", "101", "101"],
    "S": ["011", "100", "010", "001", "110"], "T": ["111", "010", "010", "010", "010"],
    "U": ["101", "101", "101", "101", "111"], "V": ["101", "101", "101", "101", "010"],
    "W": ["101", "101", "111", "111", "101"], "X": ["101", "101", "010", "101", "101"],
    "Y": ["101", "101", "010", "010", "010"], "Z": ["111", "001", "010", "100", "111"],
}

cap = cv2.VideoCapture(str(workspace / "crt_scan.mp4"))
frames = []
for _ in range(10):
    ok, fr = cap.read()
    if not ok:
        break
    frames.append(fr[..., ::-1].astype(np.float32))
cap.release()
if len(frames) != 10:
    raise RuntimeError("could not read first 10 frames")

vv, uu = np.mgrid[0:CH, 0:CW]
sx = SX0 + uu + 0.5
sy = SY0 + vv + 0.5
r2 = ((sx - CX) ** 2 + (sy - CY) ** 2) / (RN * RN)
f = 1.0 + K1 * r2
xd = CX + (sx - CX) * f
yd = CY + (sy - CY) * f
ax = xd - 0.5
ay = yd - 0.5
x0 = np.clip(np.floor(ax).astype(int), 0, W - 2)
y0 = np.clip(np.floor(ay).astype(int), 0, H - 2)
fx = np.clip(ax - x0, 0, 1).astype(np.float32)
fy = np.clip(ay - y0, 0, 1).astype(np.float32)
band = np.clip(vv // BAND_H, 0, 9)

rec = np.zeros((CH, CW, 3), dtype=np.float32)
for b in range(10):
    m = band == b
    fr = frames[b]
    c00 = fr[y0[m], x0[m]]
    c10 = fr[y0[m], x0[m] + 1]
    c01 = fr[y0[m] + 1, x0[m]]
    c11 = fr[y0[m] + 1, x0[m] + 1]
    fxm = fx[m][:, None]
    fym = fy[m][:, None]
    rec[m] = (c00 * (1 - fxm) + c10 * fxm) * (1 - fym) + (c01 * (1 - fxm) + c11 * fxm) * fym

rec8 = np.clip(rec, 0, 255).astype(np.uint8)
mask = (rec8[..., 0] > 205) & (rec8[..., 1] > 195) & (rec8[..., 2] > 170)
ys, xs = np.where(mask)
bx0, bx1, by0, by1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
bw, bh = bx1 - bx0, by1 - by0
cell = bh / 5.0
gap = (bw - 18.0 * cell) / 5.0

chars = []
for i in range(6):
    gx = bx0 + i * (3 * cell + gap)
    rows = []
    for r in range(5):
        row = ""
        for c in range(3):
            cx0 = int(round(gx + c * cell + cell * 0.2))
            cx1 = int(round(gx + (c + 1) * cell - cell * 0.2))
            cy0 = int(round(by0 + r * cell + cell * 0.2))
            cy1 = int(round(by0 + (r + 1) * cell - cell * 0.2))
            row += "1" if mask[cy0:cy1, cx0:cx1].mean() > 0.5 else "0"
        rows.append(row)
    matches = [k for k, pat in FONT3x5.items() if pat == rows]
    if len(matches) != 1:
        raise RuntimeError(f"glyph {i} does not match block font: {rows}")
    chars.append(matches[0])

code = "".join(chars)
(workspace / "answer.json").write_text(json.dumps({"code": code}) + "\n", encoding="utf-8")
print("decoded code:", code)
PY