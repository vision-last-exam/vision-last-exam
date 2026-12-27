#!/usr/bin/env python3
"""Generate the synthetic pulsed-flash thermography video for ind-thermography-void-001.

Forward model:
  theta(u) = 1 + 2 * sum_{k>=1} exp(-k^2 u)
  T(x,y,t) = T_inf(t) * [ theta(L^2/(alpha t)) + sum_i (theta(d_i^2/(alpha t)) - theta(L^2/(alpha t)))
                          * (G_{sigma(t)} * 1_{disk_i})(x,y) ]
  sigma(t) = sqrt(2 alpha t), T_inf(t) = 4 / sqrt(t) K (chosen exposure), alpha = 4 mm^2/s, L = 8 mm.
Four circular insulating flat-bottom holes with (x_mm, y_mm, radius_mm, depth_mm):
  (31, 70, 5.5, 1.5), (64, 31, 4.8, 2.5), (102, 66, 6.0, 3.5), (117, 23, 5.0, 5.0)
"""
import json
import math
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

TASK = Path(__file__).resolve().parent.parent
ASSETS = TASK / "environment" / "assets"
ASSETS.mkdir(parents=True, exist_ok=True)

W, H = 1100, 760
PX0, PY0 = 120, 80
PW, PH = 840, 600
PPM = 6.0
ALPHA = 4.0  # mm^2/s
L_MM = 8.0
TMAX = 10.0
FPS = 15
NFRAMES = 225
T_START = 0.5

DEFECTS = [
    (31.0, 70.0, 5.5, 1.5),
    (64.0, 31.0, 4.8, 2.5),
    (102.0, 66.0, 6.0, 3.5),
    (117.0, 23.0, 5.0, 5.0),
]


def f_series(u, n=12):
    s = np.ones_like(np.asarray(u, dtype=float))
    for k in range(1, n + 1):
        s = s + 2.0 * np.exp(-(k * k) * u)
    return s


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
    lut = np.zeros((256, 3), dtype=np.uint8)
    for i in range(256):
        t = i / 255.0
        for (t0, c0), (t1, c1) in zip(stops, stops[1:]):
            if t <= t1:
                u = min(max((t - t0) / (t1 - t0), 0.0), 1.0)
                lut[i] = [int(round(c0[j] * (1 - u) + c1[j] * u)) for j in range(3)]
                break
    return lut


def main():
    lut = make_lut()
    ys, xs = np.mgrid[0:PH, 0:PW]
    x_grid = (xs + 0.5) / PPM
    y_grid = (ys + 0.5) / PPM

    bg = np.zeros((H, W, 3), dtype=np.uint8)
    bg[:] = (18, 14, 24)
    rng = np.random.default_rng(2026)

    overlay = Image.new("RGB", (W, H), (0, 0, 0))
    dr = ImageDraw.Draw(overlay)
    font = None
    for fp in (
        r"C:\Windows\Fonts\arial.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    ):
        if Path(fp).exists():
            font = ImageFont.truetype(fp, 16)
            break
    if font is None:
        font = ImageFont.load_default(size=16)
    for i in range(0, 15):
        x = PX0 + int(round(i * 10 * PPM))
        dr.line([(x, PY0 - 14), (x, PY0 - 2)], fill=(220, 220, 220), width=2)
        dr.line([(x, PY0 + PH + 2), (x, PY0 + PH + 14)], fill=(220, 220, 220), width=2)
        if i % 2 == 0:
            dr.text((x - 10, PY0 - 38), str(i * 10), fill=(230, 230, 230), font=font)
    for i in range(0, 11):
        y = PY0 + int(round(i * 10 * PPM))
        dr.line([(PX0 - 14, y), (PX0 - 2, y)], fill=(220, 220, 220), width=2)
        dr.line([(PX0 + PW + 2, y), (PX0 + PW + 14, y)], fill=(220, 220, 220), width=2)
        if i % 2 == 0:
            dr.text((PX0 - 52, y - 9), str(i * 10), fill=(230, 230, 230), font=font)

    CBX0, CBY0, CBW, CBH = 1010, 110, 44, 480
    dr.rectangle([CBX0 - 2, CBY0 - 2, CBX0 + CBW + 2, CBY0 + CBH + 2], outline=(230, 230, 230), width=2)
    for i in range(0, 6):
        val = i * 2.0
        y = CBY0 + CBH - int(round(val / TMAX * CBH))
        dr.line([(CBX0 + CBW + 2, y), (CBX0 + CBW + 12, y)], fill=(230, 230, 230), width=2)
        dr.text((CBX0 + CBW + 16, y - 9), f"{val:g}", fill=(230, 230, 230), font=font)
    dr.text((CBX0 - 8, CBY0 + CBH + 16), "dT (K)", fill=(230, 230, 230), font=font)
    overlay_np = np.array(overlay)
    overlay_mask = overlay_np.sum(axis=2) > 30

    bar_vals = np.linspace(TMAX, 0, CBH)
    bar_idx = np.clip((bar_vals / TMAX * 255).round().astype(int), 0, 255)
    bar_block = np.repeat(lut[bar_idx][:, None, :], CBW, axis=1)

    masks = []
    for cx, cy, r, d in DEFECTS:
        d2 = (x_grid - cx) ** 2 + (y_grid - cy) ** 2
        masks.append((cx, cy, r, float(d), (d2 <= r * r).astype(np.float32)))

    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    vid_path = ASSETS / "input.mp4"
    writer = cv2.VideoWriter(str(vid_path), fourcc, FPS, (W, H))
    assert writer.isOpened(), "VideoWriter failed"

    for fi in range(NFRAMES):
        t = T_START + fi / FPS
        T_inf = 4.0 / math.sqrt(t)
        fL = float(f_series(np.array([L_MM * L_MM / (ALPHA * t)]))[0])
        T = np.full((PH, PW), T_inf * fL, dtype=np.float32)
        for cx, cy, r, d, disk_mask in masks:
            fd = float(f_series(np.array([d * d / (ALPHA * t)]))[0])
            sigma = math.sqrt(2.0 * ALPHA * t)  # mm
            G = cv2.GaussianBlur(disk_mask, (0, 0), sigma * PPM, borderType=cv2.BORDER_CONSTANT)
            T += np.float32(T_inf * (fd - fL)) * G
        T = T + rng.normal(0, 0.012, T.shape).astype(np.float32)
        idx = np.clip((T / TMAX * 255.0), 0, 255).astype(np.uint8)
        frame = bg.copy()
        frame[PY0:PY0 + PH, PX0:PX0 + PW] = lut[idx]
        frame[CBY0:CBY0 + CBH, CBX0:CBX0 + CBW] = bar_block
        frame[overlay_mask] = overlay_np[overlay_mask]
        frame = np.clip(
            frame.astype(np.int16) + rng.normal(0, 0.8, frame.shape).astype(np.int16), 0, 255
        ).astype(np.uint8)
        writer.write(cv2.cvtColor(frame, cv2.COLOR_RGB2BGR))
    writer.release()

    gt = {
        "task": "vle/ind-thermography-void-001",
        "defects": [
            {"x_mm": d[0], "y_mm": d[1], "depth_mm": d[3]} for d in sorted(DEFECTS, key=lambda z: z[3])
        ],
        "radii_mm": [d[2] for d in sorted(DEFECTS, key=lambda z: z[3])],
        "tolerances": {"position_mm": 3.0, "depth_mm": 0.5},
    }
    print("wrote", vid_path, f"{vid_path.stat().st_size / 1e6:.2f} MB")
    print(json.dumps(gt))


if __name__ == "__main__":
    main()