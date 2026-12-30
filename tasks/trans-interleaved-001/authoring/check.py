"""Measure identifiability, pairing margin, response to fresh ID assignment."""

import json
import sys
from pathlib import Path

import cv2
import numpy as np
from scipy.optimize import LinearConstraint, milp

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "solution"))
import recover

ws = root / "environment/assets"
gt = json.loads((root / "tests/gt.json").read_text())
print("Unique image lengths", len({p.stat().st_size for p in ws.glob("*.png")}))
x = np.stack([cv2.imread(str(ws / f"p{i:02}.png"), 0) for i in range(1, 41)]).astype(
    "f"
)
c, o = recover.align(x, 12)
v, d = recover.relative(x, 12)
a = np.array(gt["offsets"])
for j in range(3):
    ix = np.flatnonzero(c == j)
    (pivot,) = [i for i in ix if i + 1 in recover.ANCHORS]
    o[ix] += recover.ANCHORS[pivot + 1] - o[pivot]
    print(
        "Group size and wrong relative displacements",
        len(ix),
        int(np.sum(d[ix[:, None], ix] != a[ix][None, :] - a[ix][:, None])),
    )
assert np.array_equal(o, a)


def compare(px, offsets):
    s, k = recover.links(c, px, offsets)
    edges = {tuple(sorted(p - 1 for p in row if p)) for row in gt["slots"]}
    pp = recover.pairing(s)
    print("Correct slot pairs", sum(tuple(pair) in edges for pair in pp), "/ 20")
    return s


compare(x, np.zeros_like(o))
compare(x, o)
s = compare(recover.corrected(x, c, o), o)
i, j = np.where(np.triu(s) > 0)
M = (np.arange(len(s))[:, None] == i).astype(float) + (np.arange(len(s))[:, None] == j)
chosen = np.array(
    [
        (l, r)
        in {
            (int(min(q for q in row if q)) - 1, int(max(row)) - 1)
            for row in gt["slots"]
        }
        for l, r in zip(i, j)
    ]
)
second = milp(
    -s[i, j],
    integrality=1,
    constraints=[
        LinearConstraint(M, 1, 1),
        LinearConstraint(chosen.astype(float), 0, 19),
    ],
)
gap = s[i, j][chosen].sum() + second.fun
print("Pairing gap", gap)
assert gap > 0
permutation = np.random.default_rng(109901).permutation(40)
anchors = {
    i + 1: recover.ANCHORS[j + 1]
    for i, j in enumerate(permutation)
    if j + 1 in recover.ANCHORS
}
for w in [0.05, 0.075, 0.10]:
    try:
        candidate = recover.solve(x[permutation], w, anchors)
        restored = [
            [int(permutation[q - 1]) + 1 if q else 0 for q in row]
            for row in candidate["slots"]
        ]
        print(
            "Floor",
            w,
            "exact slots",
            sum(u == v for u, v in zip(restored, gt["slots"])),
            "offsets",
            int(np.sum(a[permutation] == candidate["offsets"])),
        )
        if w == 0.075:
            assert restored == gt["slots"]
    except AssertionError:
        if w == 0.075:
            raise
        print("Floor", w, "relaxed assignment does not form one path")

# The Luna reconstruction placed the true blocks 10–19, 3–9, 0–2 in this order.
# Compare the two changed joins against the recorded chronology, after solving.
pairs = np.array([sorted(v - 1 for v in q if v) for q in gt["slots"]])
_, prev = recover.links(c, recover.corrected(x, c, o), o)
for floor in (0.05, 0.075, 0.10):
    weight = recover.path(prev, pairs, floor)
    true_score = weight[3, 2] + weight[10, 9]
    alternate = weight[3, 19] + weight[0, 9]
    print(
        "Two-boundary sum, floor",
        floor,
        "recorded",
        round(float(true_score), 5),
        "Luna",
        round(float(alternate), 5),
    )
    assert true_score > alternate
