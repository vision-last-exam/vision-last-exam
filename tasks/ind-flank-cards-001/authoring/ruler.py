"""Audit geometric resolution from the archived strokes, without reading the printed values."""
from pathlib import Path
import json
import cv2 as cv
import numpy as np
from scipy.optimize import linear_sum_assignment

HERE = Path(__file__).resolve().parent
TASK = HERE.parent
ASSETS = TASK / "environment" / "assets"


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def geometry(first, both, scale):
    # The first exposure has either just the caliper, or just the traced polygon.
    polygon_first = np.ptp(np.where(first)[1]) > 50
    ruler = both & ~first if polygon_first else first
    shape = first if polygon_first else both
    rows = np.flatnonzero(ruler.any(axis=1))

    def bar(band):
        width = ruler[band].sum(1)
        return np.mean(np.arange(len(ruler))[band][width >= .90 * max(width)])

    a, b = rows[0], rows[-1]
    span = bar(slice(b - 16, b + 1)) - bar(slice(a, a + 17))
    # Mean of the outer polygon area and the sum of the enclosed holes.
    # A caliper through the polygon can divide its interior into two holes.
    contours = cv.findContours(shape, cv.RETR_CCOMP, cv.CHAIN_APPROX_SIMPLE)[0]
    px = sum(cv.contourArea(contour) for contour in contours) / 2
    return [float(span / scale * 100), float(px / scale**2 * 100)]


def test():
    data = read(ASSETS / "inspection.json")
    ids = list(data["specimens"])
    cards = list(data["cards"])
    answers = read(TASK / "tests" / "gt.json")
    pixels = {}
    for idx in ids:
        a, b = [cv.imread(str(HERE / "strokes" / (idx + suffix + ".png")), 0) > 0
                for suffix in ("_first", "_both")]
        pixels[idx] = geometry(a.astype("uint8"), b.astype("uint8"), data["specimens"][idx])
    estimates = np.asarray(list(pixels.values()))
    ledger = np.asarray(list(data["cards"].values()))[:, :2]
    offsets = estimates[:, None] - ledger[None]
    scores = {}
    for weight in (.25, .5, 1, 2, 4):
        cost = ((offsets * [1, weight]) ** 2).sum(2)
        row, col = linear_sum_assignment(cost)
        best = float(cost[row, col].sum())
        alternate = []
        for i, j in zip(row, col):
            other = cost.copy()
            other[i, j] = np.inf
            assignment = linear_sum_assignment(other)
            alternate.append(float(other[assignment].sum()))
        scores[str(weight)] = dict(
            correct=sum(cards[j] == answers[ids[i]] for i, j in zip(row, col)),
            best=best, alternative=min(alternate), gap=min(alternate) - best)
    return dict(recovered_hundredths=pixels, area_weight=scores)


if __name__ == "__main__":
    print(json.dumps(test(), indent=2))
