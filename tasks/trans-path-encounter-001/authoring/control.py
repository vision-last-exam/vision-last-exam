"""Measure decoding sensitivity to one-pixel or smaller tangential errors at the center of each bearing stroke."""

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "solution"))
from solve import decode, run


def bench():
    root = Path(__file__).resolve().parent
    answer = json.loads((root.parent / "tests/gt.json").read_text())
    data = decode(root.parent / "environment/assets/traffic.mp4")
    assert run(data) == answer
    print("Baseline 48/48")
    # Stroke extends from radius 202 to 354. Delta theta after x3 magnification.
    rng = np.random.default_rng(831)
    for noise in (0.5, 1):
        errors = []
        for trial in range(25):
            warped = [
                (p, t + np.arctan2(rng.uniform(-noise, noise, t.shape), 278) / 3)
                for p, t in data
            ]
            found = run(warped)
            diff = [k for k in answer if answer[k] != found[k]]
            if diff:
                errors.append((trial, diff))
            if trial in [4, 9, 24]:
                print("jitter", noise, "n", trial + 1, "errors", errors, flush=True)


if __name__ == "__main__":
    bench()
