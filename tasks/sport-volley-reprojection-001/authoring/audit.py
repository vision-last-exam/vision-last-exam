"""Run transfer controls against the recorded ball centres."""

import json
import runpy
from pathlib import Path
import numpy as np

root = Path(__file__).resolve().parents[1]
s = runpy.run_path(str(root / "solution/solve.py"))
gt = np.array(json.loads((root / "tests/gt.json").read_text())["trail"])
a0, b0, c0 = s["read_tracks"](root / "environment/assets")
tracks = [s["fill_gap"](a0, b0), b0, c0]


def test(name, p):
    e = np.linalg.norm(p - gt, axis=1)
    print(
        name, round(np.sqrt(np.mean(e**2)), 2), int(np.sum(e <= 18)), "/14 within 18 px"
    )


test("Centre", np.array([960, 540]))
test("Last known point", s["sample"](tracks[2], [91]))
for lag in [0, 1, 2, None, 2.5, 3]:
    test(f"Clock lag {lag}", s["solve"](tracks, lag))
test("Affine", s["solve"](tracks, model="affine"))
test("Straight gap fill", s["solve"]([a0, b0, c0]))
test("Linear wings", s["solve"]([s["fill_gap"](a0, b0, order=1), b0, c0]))
test(
    "Constant image speed between contacts",
    s["solve"]([s["fill_gap"](a0, b0, project=False), b0, c0]),
)
for j in (1,):
    # Stronger one-camera planar baseline. Fit homographies to all matched
    # observations, then transfer the same query points.
    a, b, c = map(s["contact"], tracks)
    dt = c - (a + b) / 2
    t = np.r_[7:46, 59:90]
    x = np.vstack((s["sample"](tracks[j], t - dt), s["posts"][:, 2 * j : 2 * j + 2]))
    y = np.vstack((s["sample"](tracks[2], t), s["posts"][:, 4:]))
    d = s["sample"](tracks[j], np.arange(102, 207, 8) - dt)
    import cv2

    H, _ = cv2.findHomography(x, y, 0)
    test(f"Single homography from {j}", cv2.perspectiveTransform(d[None], H)[0])
rng = np.random.default_rng(42)
orig = s["posts"]
for noise in [1, 2, 4]:
    errors = []
    for _ in range(100):
        s["solve"].__globals__["posts"] = orig + rng.normal(0, noise, orig.shape)
        p = s["solve"](tracks, dt)
        errors.append(np.sqrt(np.mean(np.sum((p - gt) ** 2, axis=1))))
    print("Post jitter", noise, "px", sum(v <= 18 for v in errors), "/100")
