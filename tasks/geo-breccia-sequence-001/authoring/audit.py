"""Repeat localization with alternative exterior filters, polar search and axial allowance."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "solution"))
from infer import estimates, gaps, solve
import numpy as np

root = Path(sys.argv[1])


def independent(field):
    winner = field.reshape((18, -1)).argmax(1)
    r, s, y = np.unravel_index(winner, field.shape[1:])
    return (s + 1).tolist(), r.tolist()


for rad, trim, a, v in [(1.5, 32, 10, 3), (1.0, 32, 8, 2), (2.0, 32, 12, 4)]:
    print("support", rad, trim, a, v, flush=True)
    z = estimates(root, rad, trim, a, v, compare=True)
    n = gaps(root, trim)
    for idx in range(4) if rad == 1.5 else [2]:
        f = np.where((n <= 35)[None, None], z[:, :, :, idx], -10.0)
        print(
            ["left", "right", "opposed", "unconstrained"][idx],
            "piecewise",
            independent(f),
            flush=True,
        )
        answer = solve(f, trim, block=90)
        print("joint", answer, flush=True)
        if idx == 2 and rad == 1.5:
            print(
                "best upper bound for changed section map",
                solve(f, trim, block=90, excluded=answer[1]),
                flush=True,
            )
            for h in [0, 18, 70, 352]:
                f = np.where((n <= h)[None, None], z[:, :, :, idx], -10.0)
                print("excluded rows allowed", h, solve(f, trim, block=90), flush=True)
    del z
