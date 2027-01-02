"""Run from the task directory after the reference solve. No network needed."""

import json
import runpy
from pathlib import Path
from collections import Counter
import numpy as np

root = Path(__file__).resolve().parents[1]
read = lambda p: json.loads((root / p).read_text())
rig = read("environment/assets/rig.json")
gt = np.array(read("tests/gt.json"))
solver = runpy.run_path(str(root / "solution/solve.py"))
grade = runpy.run_path(str(root / "tests/evaluate.py"))
plans = {s: (l, r, width) for s, l, r, width in grade["openings"](gt)}
best = sorted(
    [(max(w), m, int(np.argmax(w))) for m, (_, _, w) in plans.items()], reverse=True
)
cut = best[0][0] - 0.55 - 1e-9
print("Best, second, threshold", best[:2], cut)
n = 0
for l, r, w in plans.values():
    count = np.maximum(
        0, np.floor((r - cut / 2) * 1000) - np.ceil((l + cut / 2) * 1000) + 1
    )
    n += int(count.sum())
print("Passing grid points", n, "of", len(plans) * 601 * 200001)


def width(a):
    l, r, _ = plans[a["move"]]
    b = a["offset"] / 1000
    i = a["heading"]
    return 2 * min(b - l[i], r[i] - b)


# Give the monocular ranking exact projected rear ground midpoints. Choose
# one visible frame per car by taking the middle of its marked interval.
def ranks():
    p = np.array(rig["projections"])[0]
    uv = []
    for i, (start, marks) in enumerate(solver["marks"]):
        t = np.array(rig["poses"][start + len(marks) // 2])
        x, z = gt[i, 2:].mean(0)
        q = t[:, :3].T @ (np.array([x, 1.7, z]) - 72.97864 * t[:, 3])
        v = p @ np.r_[q, 1]
        uv.append(v[:2] / v[2])
    u, v = np.array(uv).T
    for sign in [-1, 1]:
        hist = Counter()
        for i in range(-9, 10):
            for j in range(-3, 4):
                a = sign * (u - p[0, 2] - i) / (v - p[1, 2] - j)
                pick = []
                for m in np.argsort(-a):
                    if 0 < m < 13 and all(abs(m - k) > 1 for k in pick):
                        pick.append(m)
                        if len(pick) == 3:
                            break
                hist["".join(chr(65 + m) for m in sorted(pick))] += 1
        print(
            "Ranking",
            sign,
            hist,
            "passable even with perfect placement",
            sum(n for m, n in hist.items() if max(plans[m][2]) >= cut),
        )


ranks()


def check(name, q):
    a = solver["optimize"](q)
    print(name, a, round(width(a), 3))
    return width(a) >= cut


dims = np.array(list(rig["footprints"].values()))
check(
    "even spacing",
    np.c_[np.full(14, 4.5), np.arange(14) * 4 + 2, np.full(14, 45), dims],
)
for a in [0, 30, 40, 45, 60, 90]:
    check(
        "true centres, uniform yaw " + str(a),
        np.c_[gt.mean(axis=1), np.full(14, a), dims],
    )
for s in [65, 70, 72, 73, 74, 75, 80]:
    check("estimated backs, guessed scale " + str(s), solver["recover"](rig, s))
for pitch in [11.5, 12, 12.5]:
    winners = sorted(
        [(max(w), s) for s, _, _, w in grade["openings"](gt, pitch)], reverse=True
    )
    print("Pitch", pitch, winners[:2])
rng = np.random.default_rng(42)
base = solver["marks"]
for noise in (1, 2, 4):
    results = []
    for _ in range(100):
        solver["recover"].__globals__["marks"] = [
            (s, np.array(us) + rng.normal(0, noise, len(us))) for s, us in base
        ]
        results.append(width(solver["optimize"](solver["recover"](rig, 73.1))))
    print("Gaussian mark jitter", noise, "px", sum(v >= cut for v in results), "/100")
