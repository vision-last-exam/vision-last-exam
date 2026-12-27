#!/usr/bin/env bash
set -euo pipefail

workspace="${VLE_WORKSPACE_DIR:-/workspace}"
py_bin="${VLE_PYTHON:-python3}"
mkdir -p "$workspace"

"$py_bin" - "$workspace" <<'PY'
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

workspace = Path(sys.argv[1])
W, H = 1600, 1200
F = 1800.0
CX, CY = 800.0, 600.0
R = 0.045
L = 0.072
PITCH_X = 0.008
N_TEETH = 16
N_SLOTS = 48
HEX = "0123456789ABCDEF"

CAMS = [
    (np.array([0.0, 0.0, 0.30]), np.array([1.0, 0.0, 0.0]), np.array([0.0, -1.0, 0.0]), np.array([0.0, 0.0, -1.0])),
    (np.array([0.0, 0.0, -0.30]), np.array([-1.0, 0.0, 0.0]), np.array([0.0, -1.0, 0.0]), np.array([0.0, 0.0, 1.0])),
]


def find_components(mask):
    ys, xs = np.where(mask)
    points = set(zip(ys.tolist(), xs.tolist()))
    comps = []
    while points:
        seed = points.pop()
        stack = [seed]
        comp = [seed]
        while stack:
            y, x = stack.pop()
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    if dy == 0 and dx == 0:
                        continue
                    nb = (y + dy, x + dx)
                    if nb in points:
                        points.remove(nb)
                        stack.append(nb)
                        comp.append(nb)
        if len(comp) >= 5:
            comps.append(comp)
    return comps


found = {}
for fname, cam in [("musicbox_1.png", CAMS[0]), ("musicbox_2.png", CAMS[1])]:
    img = np.asarray(Image.open(workspace / fname).convert("RGB"), dtype=np.float32)
    r, g, b = img[..., 0], img[..., 1], img[..., 2]
    mask = (r > 235) & (g > 210) & (b > 150)
    C, right, down, fwd = cam
    for comp in find_components(mask):
        arr = np.array(comp, dtype=np.float64)
        cy = arr[:, 0].mean() + 0.5
        cx = arr[:, 1].mean() + 0.5
        d = F * fwd + (cx - CX) * right + (cy - CY) * down
        A = d[1] ** 2 + d[2] ** 2
        B = 2 * (C[1] * d[1] + C[2] * d[2])
        Cq = C[1] ** 2 + C[2] ** 2 - R * R
        disc = B * B - 4 * A * Cq
        if disc <= 0 or A <= 1e-12:
            continue
        t = (-B - np.sqrt(disc)) / (2 * A)
        if t <= 0:
            continue
        P = C + t * d
        if not (-L - 1e-4 <= P[0] <= L + 1e-4):
            continue
        alpha = np.mod(np.arctan2(P[2], P[1]), 2 * np.pi)
        tooth_f = P[0] / PITCH_X + 8.5
        slot_f = alpha / (2 * np.pi / N_SLOTS)
        tooth = int(round(tooth_f))
        slot = int(round(slot_f)) % N_SLOTS
        found.setdefault((slot, tooth), 0)
        found[(slot, tooth)] += 1

ordered = sorted(found.keys())
if len(ordered) < 6:
    raise RuntimeError(f"only recovered {len(ordered)} pins")
first6 = ordered[:6]
code = "".join(HEX[t - 1] for s, t in first6)
(workspace / "answer.json").write_text(json.dumps({"code": code}) + "\n", encoding="utf-8")
print("pins recovered:", len(ordered), "first6:", first6, "code:", code)
PY