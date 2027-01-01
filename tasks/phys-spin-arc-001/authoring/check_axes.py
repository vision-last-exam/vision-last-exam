"""Camera-axis sensitivity. Rotating a vector at constant speed gives a cone test."""

from pathlib import Path
import json
import numpy as np
from recompute import counts, motion
import sys

_, zero = counts(sys.argv[1])
target = np.array(json.loads(Path("tests/gt.json").read_text())["omega"])
for name, w in zip(
    ("A", "B", "C", "D", "reference"),
    [
        [11.9, 0.1, -8.1],
        [12.8, 0.3, -8.3],
        [11.2, 0.6, -6.8],
        [12.0, -0.04, -8.3],
        [11.980275, -0.098962, -8.164715],
    ],
):
    s, q = np.linalg.norm(w), np.linalg.norm(target)
    angle = np.rad2deg(np.arccos(np.dot(w, target) / (s * q)))
    lim = np.rad2deg(np.arccos((s * s + q * q - 2.5**2) / (2 * s * q)))
    print(
        name,
        "speed",
        round(s, 3),
        "angle",
        round(angle, 3),
        "limit",
        round(lim, 3),
        "margin_deg",
        round(lim - angle, 3),
    )
    errs = [
        np.linalg.norm(w - motion(sys.argv[2], zero, j * 0.02)[0]) for j in range(-4, 6)
    ]
    print(
        "clock offsets -80..100ms",
        np.round(errs, 3),
        "passes",
        sum(e <= 2.5 for e in errs),
    )
