"""Exact independent verification of the four metric answers and track association.

Run in this directory after obtaining the UCI source table as motion.csv.
No need to regenerate video, query APIs or import the authoring pipeline.
"""

import csv
import json
from decimal import Decimal
from itertools import permutations
from pathlib import Path

BASE = Path(__file__).resolve().parent
LABELS = "PABC"


def square(p, q):
    return (p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2


def location(r, oid):
    if r["oid"] == oid:
        return Decimal(r["x"]), Decimal(r["y"])
    idx = json.loads(r["other_oid"]).index(int(oid))
    return tuple(
        json.loads(r[k], parse_float=Decimal)[idx] for k in ("other_x", "other_y")
    )


def read():
    with (BASE / "motion.csv").open(encoding="utf-8-sig") as f:
        rows = {
            (row["oid"], Decimal(row["timestamp"])): row for row in csv.DictReader(f)
        }
    with (BASE / "records.csv").open() as f:
        for scene in csv.DictReader(f):
            frames = []
            for t in range(41):
                row = rows[(scene["P"], Decimal(scene["first_s"]) + Decimal(t) / 10)]
                frames.append([location(row, scene[label]) for label in LABELS])
            places = max(
                [0]
                + [
                    -x.as_tuple().exponent
                    for frame in frames
                    for pair in frame
                    for x in pair
                    if isinstance(x, Decimal)
                ]
            )
            # Convert every finite decimal to a common integral unit. All subsequent comparisons are exact.
            scale = 10**places
            yield (
                scene["scene"],
                [
                    [tuple(int(x * scale) for x in pair) for pair in frame]
                    for frame in frames
                ],
            )


from collections import Counter


def source_points(full):
    coords = list(zip(*(p for f in full for p in f)))
    mid2 = [min(x) + max(x) for x in coords]
    return [[(2 * x - mid2[0], mid2[1] - 2 * y) for x, y in f] for f in full[::4]]


def metrics(pos, labels):
    seen = [[i for i, x in enumerate(labels) if name in x] for name in LABELS]
    path = {}
    encounter = {}
    lead = {}
    outage = {}
    for k in range(4):
        ts = seen[k]
        assert (
            ts[0] == 0 and ts[-1] == 10 and max(b - a for a, b in zip(ts, ts[1:])) == 2
        )
        outage[k] = max(
            square(pos[i][k], pos[j][k]) for i, j in zip(ts, ts[1:]) if j == i + 2
        )
        if not k:
            continue
        pairs = [(square(pos[i][0], pos[j][k]), i, j) for i in seen[0] for j in ts]
        path[k] = min(e for e, _, _ in pairs)
        encounter[k] = min(e for e, i, j in pairs if i == j)
        lead[k] = {
            0 if i < j else k if i > j else None for e, i, j in pairs if e == path[k]
        }

    def unique(d, fn=min):
        matches = [k for k, v in d.items() if v == fn(d.values())]
        assert len(matches) == 1
        return matches[0]

    q = unique(path)
    assert len(lead[q]) == 1 and None not in lead[q]
    return [
        LABELS[h]
        for h in (q, unique(encounter), next(iter(lead[q])), unique(outage, max))
    ]


def prove(points, labels):
    # Anchor square is centered on the complete bounding box. The 4 possible
    # assignments of an anonymous square are exactly its rotations about the center.
    # Use twice the speed to eliminate the dt=2 denominator and integers throughout.
    choices = []
    for t in range(11):
        indices = tuple(LABELS.index(s) for s in labels[t])
        xy = [points[t][k] for k in indices]
        candidates = []
        for j in range(4):
            for ids in permutations(range(4), len(indices)):
                candidates.append((j, ids, sum(1 << k for k in ids), tuple(xy)))
            xy = [(-y, x) for x, y in xy]
        choices.append(candidates)

    def update(parent, step, ids, obs):
        E, prev = parent
        cur = prev.copy()
        for k, pt in zip(ids, obs):
            when, x, oldv = prev[k]
            dt = step - when
            assert 1 <= dt <= 2
            vel = ((pt[0] - x[0]) * (2 // dt), (pt[1] - x[1]) * (2 // dt))
            E += dt * (vel[0] ** 2 + vel[1] ** 2)
            if oldv is not None:
                E += 16 * square(vel, oldv)
            cur[k] = (step, pt, vel)
        return E, cur

    start = (0, [(0, pos, None) for pos in points[0]])
    state = start
    for t in range(1, 11):
        ids = tuple(map(LABELS.index, labels[t]))
        state = update(state, t, ids, [points[t][k] for k in ids])
    bound = state[0] * 122 // 100
    leaves = []
    checked = Counter()

    def visit(prefix, st, unvisited, last):
        if not unvisited:
            leaves.append((prefix, st[0]))
            return
        s = 11 - len(unvisited)
        for frame in unvisited:
            if s == 10 and len(labels[frame]) < 4:
                continue
            left = unvisited - {frame}
            for rot, ids, flags, obs in choices[frame]:
                if (flags | last) != 15:
                    continue
                checked["extensions"] += 1
                res = update(st, s, ids, obs)
                if res[0] > bound:
                    checked["prefix_pruned"] += 1
                    continue
                visit(prefix + ((frame, rot, ids),), res, left, flags)

    visit((), start, set(range(1, 11)), 15)
    truth = tuple((i, 0, tuple(map(LABELS.index, labels[i]))) for i in range(1, 11))
    assert leaves == [(truth, state[0])], (len(leaves), leaves[:2])
    return checked


if __name__ == "__main__":
    expected = json.loads((BASE.parent / "tests/gt.json").read_text())
    mask = json.loads((BASE / "visible.json").read_text())
    orientations = json.loads((BASE / "views.json").read_text())
    total = Counter()
    for key, raw in read():
        pts = source_points(raw)

        # Independently recover both local horizontal orders from the source.
        def local_order(t):
            points = pts[t]
            for _ in range(orientations[key]["turns"][t]):
                points = [(-y, x) for x, y in points]
            assert len(set(x for x, y in points)) == 4
            return "".join(LABELS[j] for j in sorted(range(4), key=lambda k: points[k][0]))

        assert local_order(0).replace("P", "") == "ABC"
        assert local_order(-1) == expected[key][4]
        solution = metrics(pts, mask[key])
        assert solution == expected[key][1:4] + expected[key][5:]
        rows = prove(pts, mask[key])
        total.update(rows)
        print(key, dict(rows), "unique under 1.22 x ground-truth cost", flush=True)
    print("Total", dict(total))
    print("8 global optima, 8 initial and final orders, and 32 metric fields verified with exact source arithmetic.")
    print(
        "Visible-count histogram:",
        Counter(len(obs) for seq in mask.values() for obs in seq),
    )
