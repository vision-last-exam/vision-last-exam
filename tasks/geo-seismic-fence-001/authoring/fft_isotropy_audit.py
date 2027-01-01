#!/usr/bin/env python3
"""Audit PNG metadata purity, corner-trace integrity, exact t* ticks, and 2D FFT spectral isotropy."""

from __future__ import annotations

import json
import struct
from pathlib import Path

import numpy as np
from PIL import Image

TASK_DIR = Path(__file__).resolve().parent.parent
ASSETS_DIR = TASK_DIR / "environment" / "assets"
B_XY = 96
B_T = 128
TM = 64
SL = 56
PANEL_BOXES = {"N": (24, 52), "S": (168, 52), "W": (24, 248), "E": (168, 248)}


def png_chunk_types(raw: bytes) -> list[str]:
    assert raw.startswith(b"\x89PNG\r\n\x1a\n")
    pos = 8
    out = []
    while pos + 8 <= len(raw):
        length, ctype = struct.unpack(">I4s", raw[pos : pos + 8])
        out.append(ctype.decode("latin1"))
        pos += 12 + length
    return out


def fft_highfreq_peaks(img: np.ndarray) -> float:
    x = img.astype(np.float64)
    x = (x - x.mean()) / (x.std() + 1e-8)
    win = np.outer(np.hanning(x.shape[0]), np.hanning(x.shape[1]))
    mag = np.abs(np.fft.fftshift(np.fft.fft2(x * win)))
    h, w = mag.shape
    yy, xx = np.ogrid[:h, :w]
    cy, cx = h // 2, w // 2
    r = np.hypot(yy - cy, xx - cx)
    mask = (r > 0.35 * min(h, w)) & (np.abs(yy - cy) > 1) & (np.abs(xx - cx) > 1)
    vals = mag[mask]
    return float(vals.max() / (np.median(vals) + 1e-12))


def main() -> int:
    allowed_chunks = {"IHDR", "IDAT", "IEND"}
    pngs = sorted(ASSETS_DIR.glob("*.png"))
    assert len(pngs) == 36, f"Expected 36 PNGs, found {len(pngs)}"

    bad_chunks = []
    corner_errors = []
    tick_errors = 0
    slice_fft_ratios = []
    for p in pngs:
        chunks = png_chunk_types(p.read_bytes())
        extra = [c for c in chunks if c not in allowed_chunks]
        if extra:
            bad_chunks.append((p.name, extra))
        im = np.array(Image.open(p), dtype=np.uint8)
        if p.name.startswith("fence_"):
            assert im.shape == (400, 288), f"{p.name}: bad shape {im.shape}"
            w = {k: im[py : py + B_T, px : px + B_XY] for k, (px, py) in PANEL_BOXES.items()}
            e1 = int(np.max(np.abs(w["N"][:, 0].astype(int) - w["W"][:, 0].astype(int))))
            e2 = int(np.max(np.abs(w["N"][:, -1].astype(int) - w["E"][:, 0].astype(int))))
            e3 = int(np.max(np.abs(w["S"][:, 0].astype(int) - w["W"][:, -1].astype(int))))
            e4 = int(np.max(np.abs(w["S"][:, -1].astype(int) - w["E"][:, -1].astype(int))))
            corner_errors.append(max(e1, e2, e3, e4))
            for _, (px, py) in PANEL_BOXES.items():
                ty = py + TM
                if not (np.all(im[ty, px - 8 : px - 1] == 0) and np.all(im[ty, px + B_XY + 2 : px + B_XY + 9] == 0)):
                    tick_errors += 1
        else:
            assert im.shape == (SL, SL), f"{p.name}: bad shape {im.shape}"
            slice_fft_ratios.append(fft_highfreq_peaks(im))

    report = {
        "png_count": len(pngs),
        "non_core_png_chunks": bad_chunks,
        "max_corner_trace_error_u8": max(corner_errors),
        "tick_errors": tick_errors,
        "slice_fft_outer_peak_to_median_max": round(max(slice_fft_ratios), 2),
        "slice_fft_outer_peak_to_median_med": round(float(np.median(slice_fft_ratios)), 2),
    }
    print(json.dumps(report, indent=2))
    assert not bad_chunks, f"Unexpected PNG chunks leaked: {bad_chunks}"
    assert max(corner_errors) == 0, f"Corner identity broken: {corner_errors}"
    assert tick_errors == 0, f"t* tick misalignment: {tick_errors}"
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
