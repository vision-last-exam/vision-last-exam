#!/usr/bin/env python3
"""Blind unsupervised phase-based visual vibrometry solver for ind-modal-vibrometry-001.

Reads ONLY /workspace/clips/clip_01.mp4 .. clip_05.mp4 (zero access to tests/gt.json):
Extracts sub-pixel horizontal local Fourier phase trajectories across 64 patches straddling
the left and right vertical aluminum uprights, computes Welch overlapping power spectra in
[2.4, 6.0] Hz, and clusters the 5 estimated fundamental natural frequencies into 3 ascending tiers.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import cv2
import numpy as np


def estimate_f1_hz(mp4_path: Path) -> float:
    cap = cv2.VideoCapture(str(mp4_path))
    fps = float(cap.get(cv2.CAP_PROP_FPS))
    win_x = np.hanning(64)
    coords = None
    phases = []
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY).astype(np.float32)
        if coords is None:
            h, w = gray.shape
            xs = [round(w * f) for f in (0.11, 0.18, 0.25, 0.32, 0.72, 0.79, 0.86, 0.90)]
            ys = [round(h * f) for f in (0.14, 0.23, 0.34, 0.43, 0.52, 0.61, 0.70, 0.80)]
            coords = [(y, int(np.clip(x, 32, w - 32))) for y in ys for x in xs]
        strips = np.asarray([np.mean(gray[y - 8 : y + 8, x - 32 : x + 32], axis=0) for y, x in coords])
        strips -= np.mean(strips, axis=1, keepdims=True)
        phases.append(np.fft.rfft(strips * win_x, axis=1)[:, 2:9])
    cap.release()

    a = np.asarray(phases)
    ref = np.median(a.real, axis=0) + 1j * np.median(a.imag, axis=0)
    ang = np.angle(a * np.conj(ref))
    amp = np.abs(ref)
    keep = amp.max(axis=1) >= np.percentile(amp.max(axis=1), 50)
    traces = np.sum(ang[:, keep, :] * amp[keep, :], axis=2) / np.maximum(amp[keep, :].sum(axis=1), 1e-9)

    n_fft = 2048
    n_win = int(round(fps * 4.0))
    freq = np.fft.rfftfreq(n_fft, 1.0 / fps)
    rms = np.maximum(np.std(traces, axis=0), 1e-12)
    accum = np.zeros_like(freq)
    for i in range(0, len(traces) - n_win + 1, max(n_win // 4, 1)):
        seg = traces[i : i + n_win] - np.mean(traces[i : i + n_win], axis=0)
        sp = np.fft.rfft(seg * np.hanning(n_win)[:, None] / rms, n=n_fft, axis=0)
        accum += np.mean(np.abs(sp) ** 2, axis=1)

    mask = (freq >= 2.4) & (freq <= 6.0)
    idx = np.flatnonzero(mask)
    k = idx[int(np.argmax(accum[idx]))]
    if 0 < k < len(accum) - 1:
        la, lb, lc = np.log(np.maximum(accum[k - 1 : k + 2], 1e-30))
        denom = la - 2.0 * lb + lc
        delta = float(np.clip(0.5 * (la - lc) / denom, -0.5, 0.5)) if denom != 0 else 0.0
    else:
        delta = 0.0
    return round(float((k + delta) * fps / n_fft), 4)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workspace", default="/workspace")
    ap.add_argument("--output", default="/workspace/answer.json")
    args = ap.parse_args()

    ws = Path(args.workspace)
    freqs: dict[str, float] = {}
    for i in range(1, 6):
        cid = f"clip_{i:02d}"
        freqs[cid] = estimate_f1_hz(ws / "clips" / f"{cid}.mp4")

    # Group clips within 0.20 Hz of each other into ascending tiers
    ordered = sorted(freqs.items(), key=lambda kv: kv[1])
    clusters: list[list[str]] = []
    cluster_vals: list[list[float]] = []
    for cid, fval in ordered:
        if not clusters or (fval - float(np.mean(cluster_vals[-1]))) > 0.20:
            clusters.append([cid])
            cluster_vals.append([fval])
        else:
            clusters[-1].append(cid)
            cluster_vals[-1].append(fval)

    tier_names = ["tier_1_lowest", "tier_2_middle", "tier_3_highest"]
    tiers = {tname: sorted(clusters[idx]) for idx, tname in enumerate(tier_names)}

    Path(args.output).write_text(
        json.dumps({"modal_frequencies_hz": freqs, "frequency_tiers": tiers}, indent=2) + "\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
