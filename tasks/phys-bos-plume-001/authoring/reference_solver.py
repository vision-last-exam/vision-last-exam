#!/usr/bin/env python3
"""Blind unsupervised BOS reference solver for phys-bos-plume-001.

Reads ONLY /workspace/metadata.json and /workspace/bursts/burst_*/{tare,frame_*}.png
(zero access to tests/gt.json):
1. Demodulates sub-pixel optical refractive displacement (dx, dy) between tare.png and each
   6,000 fps frame_k.png via dense optical flow, subtracting per-frame median rigid camera shake.
2. Evaluates 4-way cardinal lag-1 2D spatio-temporal eddy advection cross-correlation along
   candidate horizontal and vertical corridors:
   - Quiescent no-flow bursts exhibit near-zero lag-1 eddy advection correlation (< 0.15).
   - Active helium-jet bursts exhibit strong lag-1 downstream eddy advection correlation (> 0.55)
     uniquely identifying flow_direction in {'left', 'right', 'up', 'down'} and sub-pixel eddy speed.
3. Localizes plume_axis_px from the baseline-subtracted transverse refractive fluctuation energy
   centroid, and assigns reynolds_number (5890 vs 11300) by ordering eddy convection speeds within
   each axial station ('S1', 'S2', 'S3').
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image


def analyze_burst(bdir: Path, n_frames: int) -> dict:
    tare = np.array(Image.open(bdir / "tare.png"), dtype=np.uint8)
    S = tare.shape[0]
    flows = []
    for idx in range(1, n_frames + 1):
        frm = np.array(Image.open(bdir / f"frame_{idx:02d}.png"), dtype=np.uint8)
        fl = cv2.calcOpticalFlowFarneback(tare, frm, None, 0.5, 2, 13, 3, 5, 1.1, 0)
        # Subtract global median rigid camera translation
        fl = fl - np.median(fl.reshape(-1, 2), axis=0)
        flows.append(fl)
    flows = np.stack(flows, axis=0)  # (T, S, S, 2)

    t_energy = np.hypot(flows[..., 0].std(axis=0), flows[..., 1].std(axis=0))

    # Candidate 1: horizontal flow ('left' or 'right'), transverse axis is y (row)
    prof_y = t_energy.mean(axis=1)
    w_y = np.clip(prof_y - np.percentile(prof_y, 40), 0.0, None) ** 2
    axis_y = float((w_y * np.arange(S)).sum() / (w_y.sum() + 1e-9))

    # Candidate 2: vertical flow ('up' or 'down'), transverse axis is x (col)
    prof_x = t_energy.mean(axis=0)
    w_x = np.clip(prof_x - np.percentile(prof_x, 40), 0.0, None) ** 2
    axis_x = float((w_x * np.arange(S)).sum() / (w_x.sum() + 1e-9))

    fluc = flows - flows.mean(axis=0, keepdims=True)

    # Evaluate lag-1 correlation along horizontal shifts dx in [-14..-2] U [+2..+14] around axis_y
    ylo, yhi = max(0, int(round(axis_y)) - 36), min(S, int(round(axis_y)) + 36)
    sub_h = fluc[:, ylo:yhi, :, :]
    corrs_h: dict[int, float] = {}
    for dx in range(-14, 15):
        if abs(dx) < 2:
            continue
        xa0, xa1 = max(0, -dx), min(S, S - dx)
        a = sub_h[:-1, :, xa0:xa1, :]
        b = sub_h[1:, :, xa0 + dx : xa1 + dx, :]
        corrs_h[dx] = float((a * b).mean() / (np.sqrt((a * a).mean() * (b * b).mean()) + 1e-9))

    # Evaluate lag-1 correlation along vertical shifts dy in [-14..-2] U [+2..+14] around axis_x
    xlo, xhi = max(0, int(round(axis_x)) - 36), min(S, int(round(axis_x)) + 36)
    sub_v = fluc[:, :, xlo:xhi, :]
    corrs_v: dict[int, float] = {}
    for dy in range(-14, 15):
        if abs(dy) < 2:
            continue
        ya0, ya1 = max(0, -dy), min(S, S - dy)
        a = sub_v[:-1, ya0:ya1, :, :]
        b = sub_v[1:, ya0 + dy : ya1 + dy, :, :]
        corrs_v[dy] = float((a * b).mean() / (np.sqrt((a * a).mean() * (b * b).mean()) + 1e-9))

    best_dx = max(corrs_h, key=corrs_h.get)
    best_ch = corrs_h[best_dx]
    best_dy = max(corrs_v, key=corrs_v.get)
    best_cv = corrs_v[best_dy]

    def subpixel_speed(cmap: dict[int, float], k: int) -> float:
        if (k - 1) in cmap and (k + 1) in cmap:
            cm, c0, cp = cmap[k - 1], cmap[k], cmap[k + 1]
            den = 2.0 * (cm - 2.0 * c0 + cp)
            if abs(den) > 1e-9:
                return abs(float(k) + (cm - cp) / den)
        return float(abs(k))

    if best_ch >= best_cv:
        max_corr = best_ch
        direction = "right" if best_dx > 0 else "left"
        axis_px = axis_y
        speed_px = subpixel_speed(corrs_h, best_dx)
    else:
        max_corr = best_cv
        direction = "down" if best_dy > 0 else "up"
        axis_px = axis_x
        speed_px = subpixel_speed(corrs_v, best_dy)

    return {
        "max_corr": max_corr,
        "direction": direction,
        "axis_px": axis_px,
        "speed_px_per_frame": speed_px,
    }


def solve_workspace(workspace: Path, out_json: Path) -> None:
    meta = json.loads((workspace / "metadata.json").read_text(encoding="utf-8"))
    burst_meta = meta["bursts"]

    stats: dict[str, dict] = {}
    for bid, binfo in sorted(burst_meta.items()):
        stats[bid] = analyze_burst(workspace / "bursts" / bid, int(binfo["num_flow_frames"]))

    # Active helium jets have coherent 6000 fps lag-1 eddy advection correlation >> 0.35;
    # quiescent ambient recordings have max_corr < 0.15.
    active_ids = {bid for bid, st in stats.items() if st["max_corr"] >= 0.35}

    # Within each station ('S1', 'S2', 'S3'), rank active bursts by sub-pixel eddy advection speed:
    # lower speed -> Re_d = 5890, higher speed -> Re_d = 11300.
    re_assign: dict[str, int] = {}
    stations = sorted({binfo["station_id"] for binfo in burst_meta.values()})
    for stn in stations:
        stn_active = [
            bid for bid in sorted(burst_meta)
            if burst_meta[bid]["station_id"] == stn and bid in active_ids
        ]
        stn_active.sort(key=lambda bid: stats[bid]["speed_px_per_frame"])
        if len(stn_active) == 2:
            re_assign[stn_active[0]] = 5890
            re_assign[stn_active[1]] = 11300
        elif len(stn_active) == 1:
            re_assign[stn_active[0]] = 11300 if stats[stn_active[0]]["speed_px_per_frame"] > 6.5 else 5890

    out_bursts: dict[str, dict] = {}
    for bid in sorted(burst_meta):
        if bid not in active_ids:
            out_bursts[bid] = {
                "flow_direction": None,
                "reynolds_number": None,
                "plume_axis_px": None,
            }
        else:
            out_bursts[bid] = {
                "flow_direction": stats[bid]["direction"],
                "reynolds_number": re_assign[bid],
                "plume_axis_px": round(stats[bid]["axis_px"], 2),
            }

    out_json.write_text(json.dumps({"bursts": out_bursts}, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workspace", default="/workspace")
    ap.add_argument("--out", default="/workspace/answer.json")
    args = ap.parse_args()
    solve_workspace(Path(args.workspace), Path(args.out))


if __name__ == "__main__":
    main()
