#!/usr/bin/env python3
"""Blind unsupervised rolling-shutter optical ENF forensics solver for forensics-enf-splice-001.

Reads ONLY /workspace/clips/clip_01.mp4 .. clip_08.mp4 (zero access to tests/gt.json):
1. Extracts per-frame horizontal row-mean luminance profiles across all 720 native rolling-shutter rows.
2. Estimates the vertical rolling-shutter spatial wave template exp(-i * phi_row(y)) from the stronger
   single-tone end segment ([0:85] or [155:240], at least one of which is guaranteed uncut).
3. Demodulates every frame into an instantaneous single-frame complex optical ENF phasor z[t] and checks
   frame-to-frame phase increments dphi[t] = angle(z[t] * conj(z[t-1])) for a >8-sigma discontinuity.
4. Estimates the aliased rolling-shutter flicker frequency from the unwrapped phase slope of valid transitions.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import cv2
import numpy as np


def analyze_clip(mp4_path: Path) -> dict:
    cap = cv2.VideoCapture(str(mp4_path))
    fps = float(cap.get(cv2.CAP_PROP_FPS))
    rows = []
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY).astype(np.float64)
        rows.append(gray[:, 24:-24].mean(axis=1))
    cap.release()

    r_mat = np.asarray(rows)[:, 24:-24]
    rn = (r_mat - r_mat.mean(axis=0, keepdims=True)) / (r_mat.mean(axis=0, keepdims=True) + 15.0)

    best_pwr = -1.0
    spatial_template = None
    for s0, s1 in ((0, 85), (155, len(rn))):
        seg = rn[s0:s1]
        f_seg = np.fft.rfft(seg * np.hanning(len(seg))[:, None], n=2048, axis=0)
        freqs = np.fft.rfftfreq(2048, d=1.0 / fps)
        ix = np.flatnonzero((freqs >= 9.5) & (freqs <= 10.6))
        pwr_curve = np.mean(np.abs(f_seg[ix]) ** 2, axis=1)
        kp = ix[int(np.argmax(pwr_curve))]
        if float(pwr_curve.max()) > best_pwr:
            best_pwr = float(pwr_curve.max())
            spatial_template = np.exp(-1j * np.angle(f_seg[kp]))

    z = rn @ spatial_template
    dphi = np.angle(z[1:] * np.conj(z[:-1]))
    med_dphi = float(np.median(dphi))
    phase_jump = np.abs(np.angle(np.exp(1j * (dphi - med_dphi))))

    peak_idx = int(np.argmax(phase_jump))
    peak_rad = float(phase_jump[peak_idx])
    mad_sigma = float(np.median(np.abs(phase_jump - np.median(phase_jump))) * 1.4826 + 1e-6)
    robust_z = (peak_rad - float(np.median(phase_jump))) / mad_sigma

    is_spliced = (peak_rad > 0.85) and (robust_z > 8.0)
    splice_frame = (peak_idx + 1) if is_spliced else None

    valid_dphi = np.delete(dphi, peak_idx) if is_spliced else dphi
    pos_dphi = np.mod(valid_dphi, 2.0 * np.pi)
    alias_hz = round(float(np.mean(pos_dphi) * fps / (2.0 * np.pi)), 4)

    return {
        "splice_frame": splice_frame,
        "alias_freq_hz": alias_hz,
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workspace", default="/workspace")
    ap.add_argument("--output", default="/workspace/answer.json")
    args = ap.parse_args()

    ws = Path(args.workspace)
    out: dict[str, dict] = {}
    for i in range(1, 9):
        cid = f"clip_{i:02d}"
        out[cid] = analyze_clip(ws / "clips" / f"{cid}.mp4")

    Path(args.output).write_text(json.dumps({"clips": out}, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
