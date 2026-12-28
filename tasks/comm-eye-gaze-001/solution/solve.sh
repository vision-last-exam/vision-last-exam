#!/usr/bin/env bash
set -euo pipefail
python3 - <<'PY'
from __future__ import annotations

import json
import math
import os
from pathlib import Path

import cv2
import numpy as np

ws = Path(os.environ.get("WORKSPACE_DIR", "/workspace"))
cfg = json.loads((ws / "calibration.json").read_text(encoding="utf-8"))


def extract_pccr(gray: np.ndarray) -> tuple[float, float]:
    h, w = gray.shape
    y0, y1 = int(h * 0.10), int(h * 0.90)
    x0, x1 = int(w * 0.10), int(w * 0.90)

    pu_m = (gray <= 22).astype(np.uint8)
    roi_m = np.zeros_like(pu_m)
    roi_m[y0:y1, x0:x1] = 1
    pu_m &= roi_m
    pu_m = cv2.morphologyEx(pu_m, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
    pu_m = cv2.morphologyEx(pu_m, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (11, 11)))
    cnts, _ = cv2.findContours(pu_m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    best = None
    for c in cnts:
        area = cv2.contourArea(c)
        if not (200.0 <= area <= 6000.0) or len(c) < 10:
            continue
        perim = cv2.arcLength(c, True)
        circ = 4.0 * math.pi * area / (perim * perim + 1e-6)
        if circ < 0.60:
            continue
        (ex, ey), (ma, MA), _ = cv2.fitEllipse(c)
        if min(ma, MA) / (max(ma, MA) + 1e-6) < 0.60:
            continue
        sc = area * circ
        if best is None or sc > best[0]:
            best = (sc, float(ex), float(ey))
    assert best is not None
    px, py = best[1], best[2]

    gx0, gx1 = max(0, int(px - 65)), min(w, int(px + 65))
    gy0, gy1 = max(0, int(py - 65)), min(h, int(py + 65))
    patch = gray[gy0:gy1, gx0:gx1].astype(np.float32)
    gmax = float(patch.max())
    gm = (patch >= max(195.0, gmax - 35.0)).astype(np.uint8)
    num, lbl, st, _ = cv2.connectedComponentsWithStats(gm)
    glints = []
    for k in range(1, num):
        a = int(st[k, 4])
        if 2 <= a <= 80:
            ys, xs = np.where(lbl == k)
            wts = np.maximum(0.0, patch[ys, xs] - 170.0)
            gx = gx0 + float((xs * wts).sum() / (wts.sum() + 1e-6))
            gy = gy0 + float((ys * wts).sum() / (wts.sum() + 1e-6))
            glints.append((math.hypot(gx - px, gy - py), gx, gy))
    assert glints
    glints.sort()
    return (px - glints[0][1], py - glints[0][2])


def poly2(vx: np.ndarray, vy: np.ndarray) -> np.ndarray:
    return np.column_stack([np.ones_like(vx), vx, vy, vx * vx, vx * vy, vy * vy])


cal_v, cal_az, cal_el = [], [], []
for item in cfg["calibration"]:
    im = cv2.imread(str(ws / item["file"]), cv2.IMREAD_GRAYSCALE)
    assert im is not None
    vx, vy = extract_pccr(im)
    cal_v.append([vx, vy])
    cal_az.append(float(item["azimuth_deg"]))
    cal_el.append(float(item["elevation_deg"]))

cal_v = np.array(cal_v, dtype=np.float64)
X_cal = poly2(cal_v[:, 0], cal_v[:, 1])
wx, *_ = np.linalg.lstsq(X_cal, np.array(cal_az, dtype=np.float64), rcond=None)
wy, *_ = np.linalg.lstsq(X_cal, np.array(cal_el, dtype=np.float64), rcond=None)

out = {}
for item in cfg["queries"]:
    im = cv2.imread(str(ws / item["file"]), cv2.IMREAD_GRAYSCALE)
    assert im is not None
    vx, vy = extract_pccr(im)
    X_q = poly2(np.array([vx]), np.array([vy]))
    out[item["query_id"]] = [round(float((X_q @ wx)[0]), 2), round(float((X_q @ wy)[0]), 2)]

(ws / "answer.json").write_text(json.dumps({"queries": out}, indent=2) + "\n", encoding="utf-8")
PY
