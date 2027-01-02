"""Contrast, components, perimeter and calibrated texture baselines."""
from pathlib import Path
import json

import cv2 as cv
import numpy as np
from scipy.optimize import linear_sum_assignment

cv.setNumThreads(1)
HERE = Path(__file__).resolve().parent
A = HERE.parent / "environment" / "assets"
D = json.loads((A / "inspection.json").read_text(encoding="utf-8"))
gold = json.loads((HERE.parent / "tests" / "gt.json").read_text(encoding="utf-8"))


def feature(im, scale):
    gray = cv.cvtColor(im, cv.COLOR_BGR2GRAY)
    b, _, r = cv.split(im.astype("int32"))
    roi = (b < r + 28) & (np.arange(gray.shape[0])[:, None] < 575)
    out = {}
    for threshold in (65, 90, 115, 140, 165, 190, 215, 0):
        level = threshold or cv.threshold(gray[roi], 0, 255, cv.THRESH_BINARY + cv.THRESH_OTSU)[0]
        mask = np.uint8((gray >= level) & roi)
        for size in (1, 9, 21):
            kernel = np.ones((size, size), "uint8")
            closed = cv.morphologyEx(mask, cv.MORPH_CLOSE, kernel)
            _, labels, stats, _ = cv.connectedComponentsWithStats(closed)
            ids = [i for i, (x, y, w, h, count) in enumerate(stats) if i and x + w > 225 and y < 315]
            h, area, perimeter = 0, 0, 0.0
            if ids:
                i = max(ids, key=lambda j: stats[j, -1])
                h, area = stats[i, 3:]
                obj = np.uint8(labels == i)
                contours = cv.findContours(obj, cv.RETR_EXTERNAL, cv.CHAIN_APPROX_SIMPLE)[0]
                contour = max(contours, key=cv.contourArea)
                perimeter = cv.arcLength(cv.approxPolyDP(contour, 2, True), True) / scale
            out[f"{threshold}_{size}"] = np.array(
                [h / scale, area / scale**2, mask.sum() / scale**2, perimeter])
    blocks = []
    for p in (gray, cv.convertScaleAbs(cv.Laplacian(gray, cv.CV_32F)),
              cv.cvtColor(im, cv.COLOR_BGR2HSV)[:, :, 1]):
        blocks.append(cv.resize(p.astype("f"), (10, 10), interpolation=cv.INTER_AREA).ravel())
        blocks.append(np.percentile(p, [10, 25, 50, 75, 90, 95, 99]))
    return out, np.concatenate(blocks)


def evaluate():
    x, z = {}, {}
    labels = D["examples"]
    target = np.asarray([v[1:] for v in labels.values()]) / 100
    scales = {**D["specimens"], **{k: v[0] for k, v in labels.items()}}
    for k, scale in scales.items():
        path = A / ("examples" if k in labels else "specimens") / (k + ".jpg")
        x[k], z[k] = feature(cv.imread(str(path)), scale)
    keys = list(D["specimens"])
    cards = list(D["cards"])
    gt = np.array(list(D["cards"].values())) / 100
    y = [cards.index(gold[k]) for k in keys]
    runs = {}

    def score(key, vals, dims, std=False):
        readings = gt[:, dims]
        mu = readings.std(0) if std else np.ones(len(dims))
        cost = (((np.asarray(vals)[:, None] - readings) / mu) ** 2).sum(-1)
        r, c = linear_sum_assignment(cost)
        runs[key] = int(np.count_nonzero(c == np.array(y)[r]))

    for tag in next(iter(x.values())):
        obs = np.array([x[k][tag] for k in keys])
        score("height_" + tag, obs[:, [0]], [0])
        score("area_" + tag, obs[:, [1]], [1])
        score("all bright pixels_" + tag, obs[:, [2]], [1])
        score("height + area_" + tag, obs[:, :2], [0, 1])
        score("perimeter_" + tag, obs[:, [3]], [2])
        score("joint_" + tag, obs[:, [0, 1, 3]], [0, 1, 2])
        score("standardized_" + tag, obs[:, [0, 1, 3]], [0, 1, 2], True)
    old = {k: np.concatenate([v[:3] for v in flags.values()]) for k, flags in x.items()}
    raw = {k: np.concatenate(list(flags.values())) for k, flags in x.items()}
    for base, f in [("regional", z), ("thresholds", old), ("extended", raw)]:
        train = np.array([f[k] for k in labels])
        mean = train.mean(0)
        std = train.std(0) + 1e-5
        X = (train - mean) / std
        query = (np.array([f[k] for k in keys]) - mean) / std
        mu = target.mean(0)
        for lam in (.1, 1, 10, 100, 1000):
            inverse = np.linalg.solve(X @ X.T + lam * np.eye(len(X)), target - mu)
            pred = mu + query @ X.T @ inverse
            name = base + "_" + str(lam)
            score(name, pred[:, :2], [0, 1])
            score("full-" + name, pred, [0, 1, 2])
            score("balanced-" + name, pred, [0, 1, 2], True)
    return runs


if __name__ == "__main__":
    print(json.dumps(evaluate(), indent=2))
