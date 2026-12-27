#!/usr/bin/env python3
"""Solvability check for art-optical-soundtrack-001 (uses only public asset + instruction parameters)."""
import json
from pathlib import Path

import numpy as np
from PIL import Image

TASK = Path(__file__).resolve().parents[1]
IMG = TASK / "environment" / "assets" / "soundtrack_scan.png"
GT = json.loads((TASK / "tests" / "gt.json").read_text(encoding="utf-8"))["code"]

X0, X1 = 260, 2852
SEARCH_Y0, SEARCH_Y1 = 300, 700
YC, AMP = 500.0, 95.0
PX_PER_SEC = 3600.0
WIN_DUR, GAP = 0.10, 0.02
FREQS = np.array([70, 95, 125, 160, 200, 245, 295, 350, 410, 475], dtype=float)

img = np.asarray(Image.open(IMG).convert("RGB"), dtype=np.float32)
gray = img @ np.array([0.299, 0.587, 0.114], dtype=np.float32)
cols = np.arange(X0, X1)


def smooth1d(v, k=5):
    pad = k // 2
    vp = np.pad(v, pad, mode="edge")
    return np.convolve(vp, np.ones(k) / k, mode="valid")


yb = np.zeros(len(cols), dtype=np.float64)
for j, x in enumerate(cols):
    col = smooth1d(gray[SEARCH_Y0:SEARCH_Y1, x], 5)
    below = np.where(col < 125.0)[0]
    if len(below) == 0:
        yb[j] = np.nan
        continue
    i1 = int(below[0])
    if i1 == 0:
        yb[j] = SEARCH_Y0
    else:
        i0 = i1 - 1
        v0, v1 = col[i0], col[i1]
        frac = (v0 - 125.0) / max(v0 - v1, 1e-6)
        yb[j] = SEARCH_Y0 + i0 + frac + 0.5

if np.isnan(yb).any():
    good = ~np.isnan(yb)
    yb = np.interp(np.arange(len(yb)), np.where(good)[0], yb[good])

s = (yb - YC) / AMP
times = (cols + 0.5 - X0) / PX_PER_SEC
digits = []
details = []
for i in range(6):
    ts = GAP + i * (WIN_DUR + GAP)
    sel = (times >= ts + 0.01) & (times < ts + WIN_DUR - 0.01)
    seg = s[sel] - s[sel].mean()
    segw = seg * np.hanning(len(seg))
    nfft = 1 << 16
    spec = np.abs(np.fft.rfft(segw, n=nfft))
    freqs_img = np.fft.rfftfreq(nfft, d=1.0 / PX_PER_SEC)
    valid = (freqs_img >= 50) & (freqs_img <= 600)
    f_est = float(freqs_img[valid][int(np.argmax(spec[valid]))])
    idx = int(np.argmin(np.abs(FREQS - f_est)))
    digits.append(str(idx))
    details.append({"window": i, "freq_est_hz": round(f_est, 3), "mapped_digit": idx,
                    "nearest_freq_hz": float(FREQS[idx]), "abs_err_hz": round(abs(f_est - FREQS[idx]), 3)})

code = "".join(digits)
print(json.dumps({"decoded": code, "gt": GT, "match": code == GT, "windows": details}, indent=2))
if code != GT:
    raise SystemExit(1)