"""Worst possible IoUs if each cell may take a nearby owner's label."""
import json
import sys
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "solution"))
sys.path.insert(0, str(ROOT / "tests"))
from evaluate import read_mask
from restore import occupied


def sensitivity():
    spec = json.loads((ROOT / "tests/gt.json").read_text())
    xyz = np.concatenate(list(occupied(ROOT / "environment/assets"))).astype("i4")
    counts = read_mask("counts", spec["cells"])
    reference = read_mask("trees", spec["returns"])
    row = np.repeat(np.arange(len(xyz), dtype="i4"), counts)
    sizes = np.bincount(reference)
    radii = [0, 1, 2, 3, 5]
    foreign = np.full(len(row), 999.0)
    added = np.zeros((len(radii), len(sizes)), dtype=np.int64)
    # A return of owner i can be lost if a different owner is within r.
    # Each such foreign return could separately be gained by that owner.
    points = xyz[row]
    for owner in range(1, len(sizes)):
        support = xyz[np.unique(row[reference == owner])]
        lo = support.min(0) - max(radii)
        hi = support.max(0) + max(radii)
        inside = reference != owner
        for axis in range(3):
            inside &= points[:, axis] >= lo[axis]
            inside &= points[:, axis] <= hi[axis]
        selected = np.flatnonzero(inside)
        near = cKDTree(support).query(
            points[selected], distance_upper_bound=max(radii) + 1
        )[0]
        foreign[selected] = np.minimum(near, foreign[selected])
        for k, r in enumerate(radii):
            added[k, owner] = np.count_nonzero(near <= r)
    for k, r in enumerate(radii):
        lost = np.bincount(reference[foreign <= r], minlength=len(sizes))
        iou = (sizes - lost)[1:] / (sizes + added[k])[1:]
        print(
            f"{10*r} cm  min {iou.min():.6f}  median {np.median(iou):.6f}"
            f"  guaranteed {sum(iou >= 0.50)}/115  at risk"
            f" {(np.flatnonzero(iou < 0.50)+1).tolist()}"
        )


if __name__ == "__main__":
    sensitivity()
