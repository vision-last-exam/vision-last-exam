"""Check whether a single global normalized intensity alignment suffices."""

from pathlib import Path

import numpy as np
import cv2 as cv
import json

root = Path(__file__).resolve().parents[1] / "environment/assets"
cv.setNumThreads(1)


def prepare(p):
    x = cv.resize(cv.imread(str(p), 0), (72, 72), interpolation=cv.INTER_AREA).astype(
        "float32"
    )
    m = cv.erode((x > 0).astype("uint8"), np.ones((5, 5), "uint8")) > 0
    return ((x - x[m].mean()) * m) / x[m].std()


def match(q, c):
    vals = []
    for angle in range(0, 360, 5):
        for scale in (0.8, 0.9, 1.0, 1.1, 1.2):
            M = cv.getRotationMatrix2D((35.5, 35.5), angle, scale)
            b = cv.warpAffine(c, M, (72, 72))
            vals.append(float(cv.matchTemplate(q, b, cv.TM_CCORR_NORMED).max()))
    return max(vals)


results = {}
for side in ["obv", "rev"]:
    ref = cv.copyMakeBorder(prepare(root / ("q_" + side + ".png")), 20, 20, 20, 20, 0)

    def one(p):
        return match(ref, prepare(p)), p.name[:3]

    scores = sorted(map(one, root.glob("c*_" + side + ".png")), reverse=True)
    results[side] = {k: s for s, k in scores}
    print(side, scores[:3])
Path(__file__).with_name("registration_results.json").write_text(
    json.dumps(results, indent=2)
)
