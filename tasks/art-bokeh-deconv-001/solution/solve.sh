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
FONT = {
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


def poly_kernel(N, R, phi_deg, ss=8):
    rpad = int(np.ceil(R)) + 3
    size = 2 * rpad + 1
    offs = np.arange(size, dtype=np.float64) - rpad
    verts = [(R * np.cos(np.deg2rad(phi_deg) + 2 * np.pi * j / N),
              R * np.sin(np.deg2rad(phi_deg) + 2 * np.pi * j / N)) for j in range(N)]
    sub = (np.arange(ss) + 0.5) / ss - 0.5
    sx, sy = np.meshgrid(sub, sub)
    sx = sx.ravel()
    sy = sy.ravel()
    k = np.zeros((size, size), dtype=np.float64)
    for iy, oy in enumerate(offs):
        for ix, ox in enumerate(offs):
            px = ox + sx
            py = oy + sy
            inside = np.ones_like(px, dtype=bool)
            for j in range(N):
                x1, y1 = verts[j]
                x2, y2 = verts[(j + 1) % N]
                inside &= ((x2 - x1) * (py - y1) - (y2 - y1) * (px - x1) >= -1e-9)
            k[iy, ix] = inside.mean()
    k /= k.sum()
    return k.astype(np.float32)


def wiener_deconv(img, kernel, lam_rel=0.002):
    hh, ww = img.shape[:2]
    kh, kw = kernel.shape
    pad = max(kh, kw) + 2
    hp, wp = hh + 2 * pad, ww + 2 * pad
    kin = np.zeros((hp, wp), dtype=np.float32)
    kin[:kh, :kw] = kernel
    kin = np.roll(kin, (-(kh // 2), -(kw // 2)), axis=(0, 1))
    fk = np.fft.rfft2(kin)
    lam = lam_rel * float(np.max(np.abs(fk) ** 2))
    filt = np.conj(fk) / (np.abs(fk) ** 2 + lam)
    out = np.zeros_like(img)
    for c in range(3):
        arr = np.zeros((hp, wp), dtype=np.float32)
        arr[pad:pad + hh, pad:pad + ww] = img[..., c]
        rec = np.fft.irfft2(np.fft.rfft2(arr) * filt, s=(hp, wp))
        out[..., c] = rec[pad:pad + hh, pad:pad + ww]
    return out


def ocr_code(rec, bx0=430, by0=500, bx1=1170, by1=700):
    lum = rec @ np.array([0.299, 0.587, 0.114], dtype=np.float32)
    mask = lum[by0:by1, bx0:bx1] < 120.0
    ys, xs = np.where(mask)
    x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    bw, bh = x1 - x0, y1 - y0
    cell = bh / 5.0
    gap = (bw - 18.0 * cell) / 5.0
    chars = []
    for i in range(6):
        gx = x0 + i * (3 * cell + gap)
        rows = []
        for r in range(5):
            row = ""
            for c in range(3):
                cy0 = int(round(y0 + r * cell + cell * 0.25))
                cy1 = int(round(y0 + (r + 1) * cell - cell * 0.25))
                cx0 = int(round(gx + c * cell + cell * 0.25))
                cx1 = int(round(gx + (c + 1) * cell - cell * 0.25))
                row += "1" if mask[cy0:cy1, cx0:cx1].mean() > 0.5 else "0"
            rows.append(row)
        matches = [k for k, pat in FONT.items() if pat == rows]
        if len(matches) != 1:
            raise RuntimeError(f"glyph {i} does not match block font: {rows}")
        chars.append(matches[0])
    return "".join(chars)


results = []
for fname, N, R, phi in [("bokeh_1.png", 7, 42.0, 10.0), ("bokeh_2.png", 5, 32.0, 36.0)]:
    im = np.asarray(Image.open(workspace / fname).convert("RGB"), dtype=np.float32)
    ker = poly_kernel(N, R, phi, ss=8)
    rec = wiener_deconv(im, ker, lam_rel=0.002)
    results.append(ocr_code(rec))

if results[0] != results[1]:
    raise RuntimeError(f"the two photos decode differently: {results}")
code = results[0]
(workspace / "answer.json").write_text(json.dumps({"code": code}) + "\n", encoding="utf-8")
print("decoded code:", code)
PY