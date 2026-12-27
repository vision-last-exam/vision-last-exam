import numpy as np
from PIL import Image
from pathlib import Path

TASK = Path(__file__).resolve().parents[1]
OUT = TASK / "authoring"
ASSETS = TASK / "environment" / "assets"
import json
GT = json.loads((TASK / "tests" / "gt.json").read_text(encoding="utf-8"))["code"]
W, H = 1600, 1200
F = 1800.0
CX, CY = 800.0, 600.0
R = 0.045
L = 0.072
PITCH_X = 0.008
N_TEETH = 16
N_SLOTS = 48
HEX = "0123456789ABCDEF"
CODE_TRUE = GT

CAMS = [
    (np.array([0.0, 0.0, 0.30]), np.array([1.0, 0.0, 0.0]), np.array([0.0, -1.0, 0.0]), np.array([0.0, 0.0, -1.0])),
    (np.array([0.0, 0.0, -0.30]), np.array([-1.0, 0.0, 0.0]), np.array([0.0, -1.0, 0.0]), np.array([0.0, 0.0, 1.0])),
]

def find_components(mask):
    visited = np.zeros_like(mask, dtype=bool)
    comps = []
    ys, xs = np.where(mask)
    points = set(zip(ys.tolist(), xs.tolist()))
    while points:
        seed = points.pop()
        stack = [seed]
        comp = [seed]
        while stack:
            y, x = stack.pop()
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    if dy == 0 and dx == 0: continue
                    np_ = (y + dy, x + dx)
                    if np_ in points:
                        points.remove(np_)
                        stack.append(np_)
                        comp.append(np_)
        if len(comp) >= 5:
            comps.append(comp)
    return comps

found = []
for ci, (fname, cam) in enumerate([("musicbox_1.png", CAMS[0]), ("musicbox_2.png", CAMS[1])]):
    img = np.asarray(Image.open(ASSETS / fname).convert("RGB"), dtype=np.float32)
    r, g, b = img[..., 0], img[..., 1], img[..., 2]
    mask = (r > 235) & (g > 210) & (b > 150)
    comps = find_components(mask)
    print(fname, "components", len(comps), "sizes", sorted([len(c) for c in comps])[:5], max([len(c) for c in comps]))
    C, right, down, fwd = cam
    for comp in comps:
        arr = np.array(comp, dtype=np.float64)
        cy = arr[:, 0].mean() + 0.5
        cx = arr[:, 1].mean() + 0.5
        d = F * fwd + (cx - CX) * right + (cy - CY) * down
        A = d[1] ** 2 + d[2] ** 2
        B = 2 * (C[1] * d[1] + C[2] * d[2])
        Cq = C[1] ** 2 + C[2] ** 2 - R * R
        disc = B * B - 4 * A * Cq
        t = (-B - np.sqrt(max(disc, 0))) / (2 * A)
        P = C + t * d
        if not (-L <= P[0] <= L):
            print("  outside length", P[0]); continue
        alpha = np.mod(np.arctan2(P[2], P[1]), 2 * np.pi)
        tooth_f = P[0] / PITCH_X + 8.5
        slot_f = alpha / (2 * np.pi / N_SLOTS)
        t_idx = int(round(tooth_f)); s_idx = int(round(slot_f)) % N_SLOTS
        found.append((s_idx, t_idx, tooth_f - t_idx, (slot_f - 2 * np.pi * s_idx / (2 * np.pi / N_SLOTS)), ci, P))

# dedupe by (slot, tooth)
uniq = {}
for f in found:
    uniq.setdefault((f[0], f[1]), f)
ordered = sorted(uniq.keys(), key=lambda x: (x[0], x[1]))
first6 = ordered[:6]
code = "".join(HEX[t - 1] for s, t in first6)
res = json.dumps({
    "images_components": len(found),
    "unique_pins": len(uniq),
    "first6": [list(x) for x in first6],
    "decoded": code,
    "gt": CODE_TRUE,
    "match": code == CODE_TRUE,
}, indent=2)
print(res)
if code != CODE_TRUE:
    raise SystemExit(1)
