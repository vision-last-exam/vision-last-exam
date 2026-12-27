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
P = 8.0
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

img = np.asarray(Image.open(workspace / "poster.png").convert("RGB"), dtype=np.float32)
blue = img[..., 2]

NFFT = 128
freqs = np.fft.fftshift(np.fft.fftfreq(NFFT, d=1.0))
FX, FY = np.meshgrid(freqs, freqs)
win = np.hanning(CELL)[:, None] * np.hanning(CELL)[None, :]


def band_energy(patch, angle_deg, rad=0.022):
    th = np.deg2rad(angle_deg)
    f = 1.0 / P
    peaks = [
        (f * np.cos(th), f * np.sin(th)),
        (-f * np.cos(th), -f * np.sin(th)),
        (-f * np.sin(th), f * np.cos(th)),
        (f * np.sin(th), -f * np.cos(th)),
    ]
    F = np.fft.fftshift(np.fft.fft2((patch - patch.mean()) * win, s=(NFFT, NFFT)))
    power = np.abs(F) ** 2
    total = 0.0
    for fx, fy in peaks:
        mask = (FX - fx) ** 2 + (FY - fy) ** 2 <= rad ** 2
        total += float(power[mask].sum())
    return total


bits = np.zeros((ROWS, COLS), dtype=np.int8)
for r in range(ROWS):
    for c in range(COLS):
        patch = blue[Y0B + r * CELL:Y0B + (r + 1) * CELL, X0B + c * CELL:X0B + (c + 1) * CELL]
        bits[r, c] = 1 if band_energy(patch, 30.0) > band_energy(patch, 0.0) else 0

digits = []
for d in range(6):
    c0 = d * 4
    rows = ["".join(str(int(bits[r, c0 + c])) for c in range(3)) for r in range(5)]
    matches = [k for k, pat in FONT.items() if pat == rows]
    if len(matches) != 1:
        raise RuntimeError(f"glyph {d} does not match font: {rows}")
    digits.append(matches[0])

code = "".join(digits)
(workspace / "answer.json").write_text(json.dumps({"code": code}) + "\n", encoding="utf-8")
print("decoded code:", code)
PY