"""Run on the released PNGs. Fit first, read the answer key only for scoring."""
from pathlib import Path
import json
import sys

import cv2 as cv
import numpy as np
from scipy.optimize import linear_sum_assignment

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "solution"))
import solver as s

ASSETS = ROOT / "environment" / "assets"


def score(candidate, gold):
    return dict(photos=sum(candidate[k][0] == x[0] for k, x in gold.items()),
                exact=sum(candidate[k] == x for k, x in gold.items()),
                wrong=[k for k in sorted(gold) if candidate[k] != gold[k]])


def independent(distance, adjacent_only=False):
    # Each unknown photo is compared directly to the two filed endpoints.
    u = np.arange(18)[:, None]
    i = np.arange(36)[None, :] + 36
    c = distance[u, i][:, :, [0, 3, 2, 1]]
    d = distance[i, u + 18]
    ratio = 0 if adjacent_only else 0.5
    costs = np.stack([c + ratio*d, d + ratio*c], axis=1).reshape(36, 36, 4)
    rows, cols = linear_sum_assignment(costs.min(axis=2))
    return {s.offset(s.GAPS[k//2], 1 + k%2):
            [s.LOOSE[j], int(costs[k, j].argmin())] for k, j in zip(rows, cols)}


def size_only():
    sizes = {k: (ASSETS / (k + ".png")).stat().st_size for k in set(s.LABELS)}
    estimates = {s.offset(k, j): (sizes[k]*(3-j) + sizes[s.offset(k, 3)]*j)/3
                 for k in s.GAPS for j in (1, 2)}
    a = sorted(estimates, key=estimates.get)
    b = sorted(s.LOOSE, key=sizes.get)
    return {k: [f, 0] for k, f in zip(a, b)}


def candidates():
    images = s.read_images(ASSETS)
    colour, tissue = s.channels(images)
    full = (colour + tissue)/2
    rgb = np.mean([s.difference(c) for c in images.transpose(3, 0, 1, 2)], axis=0)
    result, bounds = s.optimize(full, audit=True)
    methods = {"full": result, "size_only": size_only(),
               "adjacent_anchor": independent(full, True), "weighted_anchors": independent(full),
               "gray_joint": s.optimize(s.difference(images.mean(3))),
               "rgb_joint": s.optimize(rgb), "colour_joint": s.optimize(colour),
               "structure_joint": s.optimize(tissue)}
    for width in (80, 140):
        c, t = s.channels(s.read_images(ASSETS, width), radius=5.*width/110.)
        methods[f"joint_{width}"] = s.optimize((c+t)/2)
    return methods, bounds


if __name__ == "__main__":
    methods, bounds = candidates()
    gold = json.loads((ROOT / "tests" / "gt.json").read_text(encoding="utf-8"))
    measures = {label: score(result, gold) for label, result in methods.items()}
    print(json.dumps(dict(methods=measures, alternatives=bounds), indent=2))
