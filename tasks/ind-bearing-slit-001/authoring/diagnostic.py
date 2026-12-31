"""Reproduce the reviewer control on the distributed inputs.

Run with python authoring/diagnostic.py. Results are printed as JSON.
"""
from pathlib import Path
import json
import sys
import itertools

import cv2 as cv
import numpy as np
from scipy.optimize import linear_sum_assignment
from scipy.spatial.distance import cdist

base = Path(__file__).resolve().parents[1]
assets = base / "environment" / "assets"
sys.path.insert(0, str(base / "solution"))
import compute


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


gold = read(base / "tests" / "gt.json")
cv.setNumThreads(1)


def report():
    names = sorted(gold)
    shaft, cage = np.array([gold[key] for key in names]).T
    # Grant the exact shaft readings to the fixed-ratio baseline.
    low = (cage-.016)/shaft
    high = (cage+.016)/shaft
    assert low.max() > high.min()
    least_squares = (shaft @ cage) / (shaft @ shaft)
    residual = abs(least_squares * shaft - cage)
    a, b = np.argmax(low), np.argmin(high)
    def row(i):
        return [names[i], float(shaft[i]), float(cage[i]), float(low[i]), float(high[i])]

    def profile():
        result = compute.solve(assets)
        x, y = np.array([result[key] for key in names]).T
        phase = np.r_[0, x] % 1
        rate = np.diff(phase) / .04
        wrap = np.diff(np.unwrap(2*np.pi*phase)) / (2*np.pi)
        greedy = np.cumsum(np.diff(phase) % 1)
        return {"positive_modulo_max_error": float(abs(greedy-shaft).max()),
                "nearest_modulo_max_error": float(abs(np.cumsum(wrap)-shaft).max()),
                "largest_phase_jump_turns": float(abs(rate*.04).max()),
                "recovered_max_errors": [float(abs(x-shaft).max()), float(abs(y-cage).max())]}

    return {"fixed_ratio_intersection_empty": bool(low[a] > high[b]),
            "observations_id_shaft_cage_lower_upper": [row(a), row(b)],
            "best_rms_ratio": float(least_squares),
            "cage_max_error_at_best_rms": float(residual.max()),
            "cage_minimum_possible_rms": float(np.sqrt(np.mean(residual**2))),
            "wrap_controls": profile()}


if __name__ == "__main__":
    print(json.dumps(report(), indent=2))
