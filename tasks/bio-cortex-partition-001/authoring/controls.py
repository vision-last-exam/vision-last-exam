"""Endpoint baselines using public images and positions, with labels only for scoring."""

import json
from pathlib import Path
import sys

import cv2
import numpy as np
from scipy.optimize import linear_sum_assignment
from scipy.spatial.distance import cdist

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "environment/assets"
sys.path.insert(0, str(ROOT / "tests"))
from evaluate import score

cv2.setNumThreads(1)


def partition(d, a, b):
    _, cols = linear_sum_assignment(d)
    order = d[np.arange(len(cols)), cols].argsort()
    rows = order[:111]
    pairs = cols[rows]
    groups = [[int(a[i]) + 1, int(b[j]) + 1] for i, j in zip(rows, pairs)]
    for i in order[111:]:
        groups[d[i, pairs].argmin()].append(int(a[i]) + 1)
        groups[d[rows, cols[i]].argmin()].append(int(b[cols[i]]) + 1)
    return groups


def flow(planes, start, w):
    pos = start.astype(np.float32)
    for x, y in zip(planes, planes[1:]):
        new, valid, _ = cv2.calcOpticalFlowPyrLK(
            x, y, pos, None, winSize=(w, w), maxLevel=2
        )
        keep = (valid[:, 0] == 1) & (np.linalg.norm(new - pos, axis=1) < 50)
        pos[keep] = new[keep]
    return pos


def main():
    locations = np.array(json.loads((ASSETS / "probes.json").read_text()))
    a, b = [np.flatnonzero(locations[:, 2] == k) for k in (2, 38)]
    x, y = locations[a, :2], locations[b, :2]
    raw = cdist(x, y)
    baseline = [[i + 1, i + 112] for i in range(111)]
    for i in range(30):
        baseline[i].append(i + 223)
    outputs = {
        "order": baseline,
        "euclidean": partition(raw, a, b),
        "squared": partition(raw**2, a, b),
    }
    planes = [cv2.imread(str(ASSETS / f"s{i:02}.png"), 0) for i in range(2, 39)]
    for smooth in (0, 2):
        stack = [
            cv2.GaussianBlur(im, (0, 0), smooth) if smooth else im for im in planes
        ]
        for w in (15, 31, 63):
            left = flow(stack, x, w)
            right = flow(stack[::-1], y, w)
            d = (cdist(x, right) + cdist(left, y)) / 2
            outputs[f"sigma={smooth}, window={w}"] = partition(d, a, b)
    gt = json.loads((ROOT / "tests/gt.json").read_text())
    for name, groups in outputs.items():
        solved, metrics = score(dict(groups=groups), gt)
        print(
            name,
            metrics["exact_groups"],
            metrics["correct_links"],
            metrics["extra_links"],
        )


if __name__ == "__main__":
    main()
