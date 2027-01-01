"""Re-run a two-view registration sweep from the task root."""

import json, sys
from pathlib import Path
import numpy as np, cv2 as cv

sys.path.insert(0, str(Path("solution").resolve()))
from solve import Rot, bright, invert, bins, refine

src = Path("environment/assets")
views = np.stack([cv.imread(str(src / f"view{j:02}.png"), -1) for j in (0, 8)])
obs = np.loadtxt(src / "tracers.csv", skiprows=1, delimiter=",")
P, V = obs[:, :3], obs[:, 3:]
avg = V.mean(0)
avg /= np.linalg.norm(avg)
gt = Rot.from_quat(json.loads(Path("tests/gt.json").read_text())["rotation"])


def metrics(q):
    h, i, j, o, m = q
    tilt = np.degrees(np.arccos(np.clip(-(m @ avg)[2], -1, 1)))
    err = np.degrees((gt.inv() * Rot.from_matrix(m)).magnitude())
    return np.array([-h, tilt, np.linalg.norm(o - 87.5), err])


def evaluate(a, width, off):
    f = bright(invert(a, width=width))
    pairs, r, T = bins(f, P, V, angles=32, spacing=8, trans=5, offset=off)
    out = refine(f, P, pairs, r, T, num=30)
    fits = np.stack([metrics(q) for q in out])
    keep = (fits[:, 1] < 30) & (fits[:, 2] <= 28)
    print(
        width,
        off,
        "raw",
        fits[0].round(4),
        "flow and origin check",
        fits[keep][0].round(4) if keep.any() else None,
        flush=True,
    )


print(
    "Columns are contrast, mean flow tilt, translation length and reference rotation error in degrees."
)
for w in [8, 10, 12, 14, 16]:
    for o in [0, 2]:
        evaluate(views, w, o)
for j in [0, 1]:
    one = views.copy()
    one[1 - j] = 0
    print("view", j)
    evaluate(one, 10, 0)
