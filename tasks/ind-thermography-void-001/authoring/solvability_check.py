#!/usr/bin/env python3
"""Independent recovery check for ind-thermography-void-001.

Reads only /workspace/input.mp4 (here environment/assets/input.mp4), decodes the
false-colour frames through the printed 0-10 K colour bar, estimates the
defect-free cooling curve, locates the four hot-spot anomalies, and fits the
circular-gap diffusion model to recover (x_mm, y_mm, depth_mm).
"""
import json
import math
from pathlib import Path

import cv2
import numpy as np
from scipy.ndimage import maximum_filter
from scipy.optimize import least_squares

TASK = Path(__file__).resolve().parent.parent
VIDEO = TASK / "environment" / "assets" / "input.mp4"
GT = TASK / "tests" / "gt.json"

W, H = 1100, 760
PX0, PY0, PW, PH = 120, 80, 840, 600
PPM = 6.0
ALPHA = 4.0  # mm^2/s
L_MM = 8.0
TMAX = 10.0
FPS = 15
NFRAMES = 225
T_START = 0.5


def make_lut():
    stops = [
        (0.00, (0, 0, 0)),
        (0.12, (16, 0, 48)),
        (0.28, (78, 0, 110)),
        (0.45, (160, 20, 110)),
        (0.60, (225, 55, 55)),
        (0.74, (245, 120, 25)),
        (0.86, (252, 190, 45)),
        (0.95, (255, 238, 140)),
        (1.00, (255, 255, 255)),
    ]
    lut = np.zeros((256, 3), dtype=float)
    for i in range(256):
        t = i / 255.0
        for (t0, c0), (t1, c1) in zip(stops, stops[1:]):
            if t <= t1:
                u = min(max((t - t0) / (t1 - t0), 0.0), 1.0)
                lut[i] = [c0[j] * (1 - u) + c1[j] * u for j in range(3)]
                break
    return lut


def f_series(u, n=12):
    s = np.ones_like(np.asarray(u, dtype=float))
    for k in range(1, n + 1):
        s = s + 2.0 * np.exp(-(k * k) * u)
    return s


def main():
    from scipy.spatial import cKDTree

    lut = make_lut()
    tree = cKDTree(lut)
    cap = cv2.VideoCapture(str(VIDEO))
    frames = []
    for _ in range(NFRAMES):
        ok, fr = cap.read()
        if not ok:
            raise RuntimeError("short video")
        frames.append(cv2.cvtColor(fr, cv2.COLOR_BGR2RGB)[PY0:PY0 + PH, PX0:PX0 + PW])
    cap.release()

    idxs = list(range(0, NFRAMES, 3))
    times = np.array([T_START + fi / FPS for fi in idxs])
    Ts = []
    for fi in idxs:
        rgb = frames[fi][::2, ::2].reshape(-1, 3).astype(float)
        _, idx = tree.query(rgb, k=1, workers=-1)
        T = (idx.reshape(PH // 2, PW // 2) / 255.0 * TMAX).astype(np.float32)
        Ts.append(T)
    Ts = np.array(Ts)
    base = np.median(Ts, axis=(1, 2))
    C = Ts / base[:, None, None] - 1.0

    Cs = cv2.GaussianBlur(C[-15:].mean(0), (0, 0), 3)
    mx = maximum_filter(Cs, size=30)
    cand = np.argwhere((Cs == mx) & (Cs > 0.01))
    cand = sorted([(float(Cs[y, x]), (x + 0.5) * 2.0 / PPM, (y + 0.5) * 2.0 / PPM) for y, x in cand], reverse=True)
    centers = []
    for _v, xm, ym in cand:
        if all((xm - x) ** 2 + (ym - y) ** 2 > 15.0 ** 2 for x, y in centers):
            centers.append((xm, ym))
        if len(centers) == 4:
            break

    ys, xs = np.mgrid[0:Ts.shape[1], 0:Ts.shape[2]]
    xmm = (xs + 0.5) * 2.0 / PPM
    ymm = (ys + 0.5) * 2.0 / PPM
    out = []
    for cx, cy in centers:
        mask = (xmm - cx) ** 2 + (ymm - cy) ** 2 <= 2.5 ** 2
        obs = C[:, mask].mean(axis=1)

        def pred(p):
            r, d = p
            sigma = np.sqrt(2.0 * ALPHA * times)
            G = 1.0 - np.exp(-(r * r) / (2.0 * sigma * sigma))
            ratio = f_series(d * d / (ALPHA * times)) / f_series(L_MM * L_MM / (ALPHA * times)) - 1.0
            return ratio * G

        res = least_squares(lambda p: pred(p) - obs, x0=[5.0, 3.0], bounds=([1.5, 0.5], [10.0, 7.5]))
        r, d = res.x
        out.append({"x_mm": round(float(cx), 2), "y_mm": round(float(cy), 2), "depth_mm": round(float(d), 2)})
    out.sort(key=lambda z: z["depth_mm"])
    print(json.dumps({"defects": out}, indent=2))
    if GT.exists():
        gt = json.loads(GT.read_text())
        print("GT:", json.dumps(gt["defects"]))


if __name__ == "__main__":
    main()