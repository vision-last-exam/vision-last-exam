#!/usr/bin/env bash
set -euo pipefail
python3 - <<'PY'
from __future__ import annotations

import json
import math
import os
import subprocess
from pathlib import Path

import cv2
import numpy as np
from scipy.optimize import linear_sum_assignment

ws = Path(os.environ.get("WORKSPACE_DIR", "/workspace"))
cfg = json.loads((ws / "seeds.json").read_text(encoding="utf-8"))
W, H = int(cfg["width"]), int(cfg["height"])
MID_F, END_F = int(cfg["mid_frame"]), int(cfg["final_frame"])
cx_c, cy_c = float(cfg["track_center"][0]), float(cfg["track_center"][1])

raw = subprocess.run(
    ["ffmpeg", "-v", "error", "-i", str(ws / cfg["video"]), "-f", "rawvideo", "-pix_fmt", "yuv420p", "-"],
    capture_output=True, check=True,
).stdout
fsz = H * W * 3 // 2
n = len(raw) // fsz
buf = np.frombuffer(raw[: n * fsz], dtype=np.uint8).reshape(n, fsz)
grays = [buf[i, : H * W].reshape(H, W).astype(np.float32) for i in range(n)]

bg_g = np.median(np.stack(grays[::15], axis=0), axis=0)


def log_grad(g: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    lg = np.log(g + 15.0)
    return cv2.Sobel(lg, cv2.CV_32F, 1, 0, ksize=3), cv2.Sobel(lg, cv2.CV_32F, 0, 1, ksize=3)


bg_gx, bg_gy = log_grad(bg_g)
yy, xx = np.ogrid[:H, :W]
rr = np.hypot(xx - cx_c, yy - cy_c)
ring_mask = ((rr >= 115.0) & (rr <= 262.0)).astype(np.float32)


def detect_bikes(t: int) -> np.ndarray:
    gx, gy = log_grad(grays[t])
    gd = np.hypot(gx - bg_gx, gy - bg_gy)
    tp = max(0, t - 4)
    tn = min(n - 1, t + 4)
    mot = np.maximum(
        np.abs(np.log(grays[t] + 15.0) - np.log(grays[tp] + 15.0)),
        np.abs(np.log(grays[t] + 15.0) - np.log(grays[tn] + 15.0)),
    )
    score = gd * np.clip(mot * 4.5, 0.0, 1.0) * ring_mask
    sm = cv2.GaussianBlur(score, (0, 0), 4.5)
    dil = cv2.dilate(sm, np.ones((15, 15), np.uint8))
    ys, xs = np.where((sm == dil) & (sm > 0.038))
    return np.stack([xs, ys], axis=1).astype(np.float32) if len(xs) else np.zeros((0, 2), np.float32)


def ang_diff(a: float, b: float) -> float:
    return (a - b + math.pi) % (2.0 * math.pi) - math.pi


tracks = []
for sd in cfg["riders"]:
    x0, y0 = float(sd["init_center"][0]), float(sd["init_center"][1])
    r = math.hypot(x0 - cx_c, y0 - cy_c)
    th = math.atan2(y0 - cy_c, x0 - cx_c)
    tracks.append([sd["rider_id"], x0, y0, r, th, 0.0, -0.012, 0])

snaps: dict[int, dict[str, list[float]]] = {}
for t in range(1, n):
    dts = detect_bikes(t)
    preds = []
    for tr in tracks:
        pr = tr[3] + tr[5] * (0.85 ** tr[7])
        vth = max(-0.025, min(-0.004, tr[6]))
        pth = tr[4] + vth
        preds.append((cx_c + pr * math.cos(pth), cy_c + pr * math.sin(pth), pr, pth))
    if len(dts) > 0:
        C = np.full((len(tracks), len(dts)), 1e6)
        for ti, (px, py, pr, pth) in enumerate(preds):
            gate = 13.0 + min(22.0, tracks[ti][7] * 2.5)
            ds = np.linalg.norm(dts - [px, py], axis=1)
            ok = np.where(ds < gate)[0]
            C[ti, ok] = ds[ok]
        ri, cj = linear_sum_assignment(C)
        mt = set()
        for ti, j in zip(ri, cj):
            if C[ti, j] < 500.0:
                tr = tracks[ti]
                nx, ny = float(dts[j, 0]), float(dts[j, 1])
                nr = math.hypot(nx - cx_c, ny - cy_c)
                nth = math.atan2(ny - cy_c, nx - cx_c)
                dt = tr[7] + 1.0
                tr[5] = 0.72 * tr[5] + 0.28 * ((nr - tr[3]) / dt)
                tr[6] = 0.72 * tr[6] + 0.28 * (ang_diff(nth, tr[4]) / dt)
                tr[1], tr[2], tr[3], tr[4], tr[7] = nx, ny, nr, nth, 0
                mt.add(ti)
        for ti, tr in enumerate(tracks):
            if ti not in mt:
                px, py, pr, pth = preds[ti]
                tr[1], tr[2], tr[3], tr[4] = px, py, pr, pth
                tr[7] += 1
    if t in (MID_F, END_F):
        snaps[t] = {tr[0]: [round(float(tr[1]), 1), round(float(tr[2]), 1)] for tr in tracks}

out = {
    sd["rider_id"]: {
        "mid_center": snaps[MID_F][sd["rider_id"]],
        "final_center": snaps[END_F][sd["rider_id"]],
    }
    for sd in cfg["riders"]
}
(ws / "answer.json").write_text(json.dumps({"riders": out}, indent=2) + "\n", encoding="utf-8")
PY
