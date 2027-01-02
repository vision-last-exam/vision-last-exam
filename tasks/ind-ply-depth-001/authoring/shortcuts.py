"""Can a static contrast or sharpness map across the disk rank all four sites?"""
import json
from pathlib import Path
import sys

import numpy as np

TASK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TASK / "solution"))
from compute import scans, ranked


def check():
    v = scans(TASK / "environment/assets")
    y, x = np.indices(v.shape[2:])
    r = np.hypot(y - 23, x - 23.5)
    gx = np.gradient(v, axis=-1)
    gy = np.gradient(v, axis=-2)
    lap = 4*v - np.roll(v, 1, -2) - np.roll(v, -1, -2)
    lap -= np.roll(v, 1, -1) + np.roll(v, -1, -1)
    # No drive-frequency information. Integrate over all time samples.
    maps = {"contrast": (v*v).mean(1), "gradient": (gx*gx + gy*gy).mean(1),
            "curvature": (lap*lap).mean(1)}
    key = "".join(json.loads((TASK / "tests/gt.json").read_text())["order"])
    matches = {}
    for name, signal in maps.items():
        for normalise in ([False] if name == "contrast" else [False, True]):
            for relative in (False, True):
                orders = []
                def feature(mask):
                    value = signal[:, mask].mean(1)
                    if normalise:
                        value = value / maps["contrast"][:, mask].mean(1)
                    return value
                for radius in (3, 4, 5, 6, 7):
                    for lo, hi in ([(7, 12), (9, 14), (12, 17)] if relative else [(0, 0)]):
                        value = feature(r < radius)
                        if relative:
                            value /= feature((r > lo) & (r < hi))
                        orders.append("".join(ranked(value)))
                label = name + ("_normalized" if normalise else "") + ("_ratio" if relative else "")
                matches[label] = {"descending": orders, "exact": orders.count(key),
                                  "reverse": orders.count(key[::-1])}
    return matches


if __name__ == "__main__":
    print(json.dumps(check(), indent=2))
