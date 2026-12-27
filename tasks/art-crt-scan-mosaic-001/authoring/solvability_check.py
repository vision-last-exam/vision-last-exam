import cv2
import numpy as np
from PIL import Image
from pathlib import Path

TASK = Path(__file__).resolve().parents[1]
OUT = TASK / "authoring"
VID = TASK / "environment" / "assets" / "crt_scan.mp4"
import json
GT = json.loads((TASK / "tests" / "gt.json").read_text(encoding="utf-8"))["code"]
W, H = 800, 600
CW, CH = 640, 480
SX0, SY0 = 80.0, 60.0
CX, CY = 400.0, 300.0
K1 = -0.10
RN = 400.0
BAND_H = CH // 10
CODE = "R8T2K5"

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

cap = cv2.VideoCapture(str(VID))
frames = []
for _ in range(10):
    ok, fr = cap.read()
    assert ok
    frames.append(fr[..., ::-1].astype(np.float32))
cap.release()

# forward-map each canvas pixel centre into frame of its band, bilinear sample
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
    c00 = fr[y0[m], x0[m]]; c10 = fr[y0[m], x0[m] + 1]
    c01 = fr[y0[m] + 1, x0[m]]; c11 = fr[y0[m] + 1, x0[m] + 1]
    fxm = fx[m][:, None]; fym = fy[m][:, None]
    rec[m] = (c00 * (1 - fxm) + c10 * fxm) * (1 - fym) + (c01 * (1 - fxm) + c11 * fxm) * fym

rec8 = np.clip(rec, 0, 255).astype(np.uint8)
Image.fromarray(rec8).save(OUT / "reconstructed.png")

# OCR the blocky text: isolate bright cream pixels
mask = (rec8[..., 0] > 205) & (rec8[..., 1] > 195) & (rec8[..., 2] > 170)
ys, xs = np.where(mask)
print("bright bbox:", xs.min(), xs.max(), ys.min(), ys.max(), "pixels", len(xs))
bx0, bx1, by0, by1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
bw, bh = bx1 - bx0, by1 - by0
print("bbox size", bw, bh)
# derive glyph layout from bbox: 6 chars, 3x5 cells, gap = cell/ ? Actually infer cell = bh/5 and gap = (bw - 18*cell)/5
cell = bh / 5.0
gap = (bw - 18.0 * cell) / 5.0
print("inferred cell/gap", round(cell, 2), round(gap, 2))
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
            frac = mask[cy0:cy1, cx0:cx1].mean()
            row += "1" if frac > 0.5 else "0"
        rows.append(row)
    matches = [k for k, pat in FONT3x5.items() if pat == rows]
    chars.append(matches[0] if len(matches) == 1 else "?" + "/".join(rows))
code = "".join(chars)
print(json.dumps({"decoded": code, "gt": GT, "match": code == GT, "block_bbox": [int(bx0), int(by0), int(bx1), int(by1)], "inferred_cell": round(float(cell), 2), "inferred_gap": round(float(gap), 2)}, indent=2))
if code != GT:
    raise SystemExit(1)