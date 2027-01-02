"""Render all columns in the query frame using the saved similarity transforms."""

import json
from pathlib import Path
import cv2 as cv
import numpy as np

cv.setNumThreads(1)
here = Path(__file__).resolve().parent
data = here.parent / "environment/assets"
ranks = json.loads((here / "rankings.json").read_text())
paper = np.full((1060, 1600, 3), (246, 248, 249), np.uint8)
ink = (54, 43, 30)
teal = (93, 108, 0)
rust = (32, 74, 170)


def text(s, x, y, size=0.7, color=ink, weight=1):
    cv.putText(
        paper, s, (x, y), cv.FONT_HERSHEY_SIMPLEX, size, color, weight, cv.LINE_AA
    )


text("Die links   /   RRC 361/1c", 28, 47, 1.1, ink, 2)
text(
    "Candidate strikes aligned to the query. Black marks missing support. The last column restores the earlier competitor.",
    28,
    86,
    0.71,
)
for i, side in enumerate(("obv", "rev")):
    entries = ranks[side]
    ids = [r["id"] for r in entries]
    y = 160 + i * 448
    for col, (title, key) in enumerate(
        zip(
            ["Query", "Catalogue mate", "Runner-up", "Restored competitor"],
            ["q", *ids[:2], "c42"],
        )
    ):
        x = 28 + col * 390
        g = cv.imread(str(data / f"{key}_{side}.png"), 0)
        tag = ("OBVERSE" if not i else "REVERSE") + "   /   q"
        if col:
            idx = ids.index(key)
            rec = entries[idx]
            angle, scale, tx, ty = rec["pose"]
            M = cv.getRotationMatrix2D((231.5, 231.5), angle, scale)
            M[:, 2] += np.array([tx, ty]) * 464 / 96
            g = cv.warpAffine(g, M, g.shape)
            tag = f"{key}    rank {idx+1}    {rec['score']:.5f}"
        color = [ink, teal, rust, ink][col]
        text(title, x, y - 33, 0.75, color, 2)
        text(tag, x, y - 7, 0.6, color)
        paper[y : y + 370, x : x + 370] = cv.cvtColor(
            cv.resize(g, (370, 370), interpolation=cv.INTER_AREA), cv.COLOR_GRAY2BGR
        )
text(
    "One similarity per strike    /    Scores compare fine edge orientations relative to broad contour agreement.",
    28,
    1027,
    0.73,
)
cv.imwrite(str(here / "evidence_crops.png"), paper)
