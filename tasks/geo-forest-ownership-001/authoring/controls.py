"""Simple controls. No private labels are read during prediction."""

import json
import sys
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "solution"))
sys.path.insert(0, str(ROOT / "tests"))
from evaluate import score
from restore import occupied


def partition(x):
    # Fit 115 centroids to a uniform subsample of the occupied cells.
    rng = np.random.default_rng(2026)
    sample = x[rng.choice(len(x), size=100000, replace=False)].astype(float)
    centers = sample[rng.choice(len(sample), size=115, replace=False)]
    for _ in range(30):
        ll = cKDTree(centers).query(sample)[1]
        for i in range(115):
            group = sample[ll == i]
            if len(group):
                centers[i] = group.mean(axis=0)
    return cKDTree(centers).query(x)[1] + 1


def report(name, labels):
    pred = {"labels": labels.astype("u1").tobytes().hex()}
    print(
        name, score(pred, json.loads((ROOT / "tests/gt.json").read_text())), flush=True
    )


if __name__ == "__main__":
    report("order", 1 + np.arange(2247071) % 115)
    report("random", np.random.default_rng(2026).integers(1, 116, size=2247071))
    points = np.concatenate(list(occupied(ROOT / "environment/assets")))
    report("xy", partition(points[:, :2]))
    report("xyz", partition(points))
