"""Use only the delivered tactile images and measured motions to test ridge consistency."""

from pathlib import Path
import sys, json
import numpy as np

base = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(base / "solution"))
from solve import signals, ridges


def test():
    a, p, r = signals(base / "environment/assets")
    y = ridges(a)
    y = y[(y[:, 4] > 26) & (y[:, 0] >= 27) & (y[:, 0] <= 42)]
    pts = np.c_[
        np.full(len(y), -15.5 * 16 / 120), (79.5 - y[:, 1]) * 19 / 160, np.zeros(len(y))
    ]
    i = y[:, 0].astype(int)
    out = {}
    for j in range(24):
        q = p[j, i] + np.einsum("tij,tj->ti", r[j, i], pts)
        g = r[j, i].mean(0)
        z = (q - q.mean(0)) @ g
        k = np.mean(y[:, 2]) * 19 / 160 / (16 / 120)
        perp = (z[:, 1] + z[:, 0] * k) / np.sqrt(1 + k * k)
        loc = np.c_[perp, z[:, 2]]
        tests = {}
        for title, train, test in [
            ("first_half", i < 35, i >= 35),
            ("last_half", i >= 35, i < 35),
            ("odd", i % 2 == 1, i % 2 == 0),
        ]:
            cut = loc[test] - loc[train].mean(0)
            tests[title] = float(np.sqrt(np.mean(np.sum(cut**2, axis=1))))
        out[chr(65 + j)] = {
            "across_rms": float(np.std(perp)),
            "depth_rms": float(np.std(z[:, 2])),
            "across_span": float(np.ptp(perp)),
            "depth_span": float(np.ptp(z[:, 2])),
            "residuals": np.c_[i, perp, z[:, 2]].round(5).tolist(),
            "held_centre_error": tests,
        }
    return out


if __name__ == "__main__":
    print(json.dumps(test(), indent=2))
