"""Evaluate ranking and candidate stability without ground truth."""

from pathlib import Path
import sys
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "solution"))
from infer import facets, solve, rank, paired_features

root = Path(sys.argv[1])
fs = facets(root)
rows = solve(fs)
print(len(fs), "patches", len(rows), "poses")
components = paired_features(fs, rows)
for floor in [0.004, 0.008, 0.010, 0.012, 0.015, 0.020]:
    pairs, ranking = rank(rows, fs, floor, components=components)
    print(floor, pairs, [(r[:2], round(float(s), 2)) for s, r in ranking[:3]])
for shape in (0, 1, 2, 4, 8):
    for tilt in (0, 1, 4, 12):
        picked, scores = rank(rows, fs, 0.01, shape, tilt, components)
        print(
            "shape",
            shape,
            "tilt",
            tilt,
            picked,
            "top scores",
            [(r[:2], round(float(s), 2)) for s, r in scores[:4]],
        )
for name, k in [
    ("area", lambda r: r[6]),
    ("overlap", lambda r: r[4]),
    ("correlation", lambda r: r[3]),
    ("low residual", lambda r: -r[5]),
]:
    used = set()
    chosen = []
    for row in sorted(rows, key=k, reverse=True):
        if not used.intersection(row[:2]):
            chosen.append(row[:2])
            used.update(row[:2])
            if len(chosen) == 2:
                break
    print(name, chosen)
for steps in (1.5, 3, 4):
    # in units of one scaled light quantization step
    check = facets(root, eps=steps * np.sqrt(2) / 255)
    trial = solve(check)
    winners, ranking = rank(trial, check)
    print(
        "curl",
        steps,
        len(check),
        len(trial),
        winners,
        [(r[:2], round(float(s), 2)) for s, r in ranking[:3]],
        flush=True,
    )
