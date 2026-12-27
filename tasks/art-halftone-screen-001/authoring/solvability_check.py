#!/usr/bin/env python3
"""Solvability check for art-halftone-screen-001 (uses only public PNG + stated model)."""
import json
from pathlib import Path

import numpy as np
from PIL import Image

TASK = Path(__file__).resolve().parents[1]
IMG = TASK / "environment" / "assets" / "poster.png"
GT = json.loads((TASK / "tests" / "gt.json").read_text(encoding="utf-8"))["code"]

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

img = np.asarray(Image.open(IMG).convert("RGB"), dtype=np.float32)
blue = img[..., 2]
NFFT = 128
freqs = np.fft.fftshift(np.fft.fftfreq(NFFT, d=1.0))
FX, FY = np.meshgrid(freqs, freqs)
win = np.hanning(CELL)[:, None] * np.hanning(CELL)[None, :]


def band_energy(patch, angle_deg, rad=0.022):
    th = np.deg2rad(angle_deg)
    f = 1.0 / P
    peaks = [
        (f * np.cos(th), f * np.sin(th)), (-f * np.cos(th), -f * np.sin(th)),
        (-f * np.sin(th), f * np.cos(th)), (f * np.sin(th), -f * np.cos(th)),
    ]
    F = np.fft.fftshift(np.fft.fft2((patch - patch.mean()) * win, s=(NFFT, NFFT)))
    power = np.abs(F) ** 2
    total = 0.0
    for fx, fy in peaks:
        mask = (FX - fx) ** 2 + (FY - fy) ** 2 <= rad ** 2
        total += float(power[mask].sum())
    return total


bits = np.zeros((ROWS, COLS), dtype=np.int8)
margins = []
for r in range(ROWS):
    for c in range(COLS):
        patch = blue[Y0B + r * CELL:Y0B + (r + 1) * CELL, X0B + c * CELL:X0B + (c + 1) * CELL]
        e0 = band_energy(patch, 0.0)
        e30 = band_energy(patch, 30.0)
        bits[r, c] = 1 if e30 > e0 else 0
        margins.append(max(e30 / max(e0, 1e-9), e0 / max(e30, 1e-9)))

digits = []
for d in range(6):
    c0 = d * 4
    rows = ["".join(str(int(bits[r, c0 + c])) for c in range(3)) for r in range(5)]
    matches = [k for k, pat in FONT.items() if pat == rows]
    digits.append(matches[0] if len(matches) == 1 else "?")
code = "".join(digits)
print(json.dumps({
    "decoded": code,
    "gt": GT,
    "match": code == GT,
    "cells": int(bits.size),
    "min_energy_ratio": round(float(min(margins)), 2),
    "median_energy_ratio": round(float(np.median(margins)), 2),
}, indent=2))
if code != GT:
    raise SystemExit(1)