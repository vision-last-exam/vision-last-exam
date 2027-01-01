"""Recompute a sensitivity table from unmodified offline answers and source masks."""
import json
from pathlib import Path

import cv2
import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import maximum_bipartite_matching

base = Path(__file__).resolve().parent
tests = base.parent / "tests"
spec = json.loads((tests / "gt.json").read_text())
n = spec["trees"]


def mask(name, length):
    p = tests / "gt_masks" / (name + ".png")
    return cv2.imread(str(p), cv2.IMREAD_UNCHANGED).ravel()[:length]


def analyze(d):
    payload = json.loads((d / "answer.json").read_text())
    report = json.loads((d / "report.json").read_text())["metrics"]
    labels = np.frombuffer(bytes.fromhex(payload["labels"]), dtype="u1")
    counts = mask("counts", spec["cells"])
    ids = mask("trees", spec["returns"])
    mat = np.zeros((n, n), dtype=np.int64)
    np.add.at(mat, (ids - 1, np.repeat(labels, counts) - 1), 1)
    size = mat.sum(axis=1)
    union = size[:, None] + mat.sum(axis=0) - mat
    print(d.name)
    for percent in [25, 30, 40, 50, 60]:
        edges = csr_matrix(100 * mat >= percent * union)
        matches = maximum_bipartite_matching(edges, perm_type="column")
        recovered = int((matches >= 0).sum())
        print(f"  IoU {percent/100:.2f}   {recovered}/{n}")
        if percent == 50:
            assert recovered == report["matched_trees"]
            missed = matches < 0
    for lo, hi in [(0, 1000), (1000, 10000), (10000, 100000), (100000, spec["returns"])]:
        group = (lo <= size) & (size < hi)
        print(f"  [{lo},{hi}) returns   {(~missed & group).sum()}/{group.sum()}")
    # Best single label captures <60% of the reference support.
    fragmented = missed & (5 * mat.max(axis=1) < 3 * size)
    # An individual label swallows >70% but contains even more of another tree.
    absorbed = missed & ((10 * mat > 7 * size[:, None]) & (mat < mat.max(0))).any(1)
    print(f"  fragmented {fragmented.sum()}, absorbed {absorbed.sum()}")
    print(f"  all unmatched IDs {list(map(int, np.flatnonzero(missed)+1))}")
    return missed


if __name__ == "__main__":
    failures = [analyze(d) for d in sorted((base / "blind").glob("gpt-*"))]
    common = np.logical_and.reduce(failures)
    print("Common misses", list(map(int, np.flatnonzero(common) + 1)))
