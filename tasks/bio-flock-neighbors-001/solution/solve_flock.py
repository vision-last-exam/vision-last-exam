"""Track the twelve first-frame seeds from the prompt using local contrast."""

import sys, cv2, json
import numpy as np
from pathlib import Path
from scipy.spatial.distance import cdist
from scipy.optimize import linear_sum_assignment

seeds = np.array(
    [
        (854, 638),
        (995, 675),
        (1408, 891),
        (1524, 200),
        (2033, 573),
        (2390, 899),
        (2609, 585),
        (2711, 569),
        (2738, 514),
        (2828, 490),
        (2842, 687),
        (2863, 920),
    ]
)


def solve(filename, threshold=23):
    v = cv2.VideoCapture(str(filename))
    p = seeds.copy()
    speed = np.zeros_like(p)
    totals = np.zeros(len(p), int)
    while True:
        ok, f = v.read()
        if not ok:
            break
        gray = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY)
        contrast = cv2.subtract(cv2.blur(gray, (45, 45)), gray)
        mask = cv2.morphologyEx(
            (contrast > threshold).astype("uint8"),
            cv2.MORPH_CLOSE,
            np.ones((5, 5), "uint8"),
        )
        _, _, s, c = cv2.connectedComponentsWithStats(mask)
        c = c[(s[:, 4] > 10) & (s[:, 4] < 750)]
        costs = cdist(p + speed, c)
        ids, cols = linear_sum_assignment(costs)
        assert costs[ids, cols].max() < 25
        q = c[cols]
        totals += (cdist(q, q) <= 450).sum(axis=1) - 1
        speed = 0.5 * speed + 0.5 * (q - p)
        p = q
    v.release()
    return {"totals": totals.tolist()}


if __name__ == "__main__":
    Path(sys.argv[2]).write_text(json.dumps(solve(sys.argv[1])) + "\n")
