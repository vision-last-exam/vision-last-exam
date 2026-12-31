"""Recompute the public solution, then assess accuracy and ablations."""

import hashlib
import json
import os
import sys
from pathlib import Path

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, linear_sum_assignment, milp
from scipy.sparse import coo_matrix

ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "solution"))
import measure
import pair


def simple(landmarks):
    """Same coarse pose, one peak from one normalized template per point."""
    model = measure.Atlas(
        [measure.read("ref", i + 1) for i in range(len(landmarks))],
        np.asarray(landmarks),
    )
    locations = []
    for index in range(180):
        im = measure.read("w", index + 1)
        mat, origin = measure.pose(im, model.view)
        contrast, _ = measure.maps(im, mat, origin)
        found = []
        for center, template in zip(model.mean, model.patches):
            scores = measure.correlate(
                measure.crop(contrast, center, 58), template[0], 14.0
            )
            peak = np.unravel_index(scores.argmax(), scores.shape)
            found.append(
                (center + measure.OFFSETS[peak] - measure.CENTER) @ mat + origin
            )
        locations.append(found)
    return np.array(locations)


def discrete(cost):
    # An ablated score can have a fractional LP optimum. Cover each record
    # and each photograph once with integer variables. The sum of reduced
    # costs is the excess over a common lower bound on every assignment.
    _, _, _, rows, photos = pair.price(cost)
    reduced = cost - rows[:, None] - (photos[pair.LEFT] + photos[pair.RIGHT])
    assert reduced.min() > -1e-7
    reduced = np.maximum(reduced, 0.0)
    for limit in (1.0, 4.0, 12.0):
        r, c = np.where(reduced < limit)
        v = np.r_[r, 90 + pair.LEFT[c], 90 + pair.RIGHT[c]]
        incidence = coo_matrix(
            (np.ones(v.size), (v, np.tile(np.arange(len(r)), 3))), shape=(270, len(r))
        ).tocsc()
        result = milp(
            reduced[r, c],
            integrality=1,
            bounds=Bounds(0, 1),
            constraints=LinearConstraint(incidence, 1, 1),
            options={"time_limit": 15, "mip_rel_gap": 0.0},
        )
        if result.success and result.fun < limit - 1e-5:
            assert np.array_equal(r[result.x > 0.5], pair.ROWS)
            return c[result.x > 0.5]
    return None


def report(label, cost, truth):
    left, right = pair.LEFT, pair.RIGHT
    ids = cost.argmin(axis=1)
    print(
        label,
        "independent",
        int((truth == ids).sum()),
        "distinct photos",
        len(np.unique(np.r_[left[ids], right[ids]])),
        end=" ",
    )
    free = np.ones(180, bool)
    greedy = np.full(90, -1)
    for idx in cost.ravel().argsort(kind="stable"):
        row, col = divmod(idx, len(left))
        a, b = left[col], right[col]
        if greedy[row] < 0 and free[a] and free[b]:
            greedy[row] = col
            free[[a, b]] = False
            if not free.any():
                break
    print("greedy", int((truth == greedy).sum()), end=" ")
    try:
        proposal = pair.solve(cost)
    except ValueError:
        answer = discrete(cost)
        print(
            "LP fractional, integer",
            int((truth == answer).sum()) if answer is not None else "uncertified",
        )
    else:
        print("LP", int((truth == proposal).sum()))


def swaps(label, cost, truth):
    table = cost[:, truth]
    own = table.diagonal()
    x, y = np.triu_indices(90, 1)
    gap = table + table.T - own[None, :] - own[:, None]
    a, b = linear_sum_assignment(table)
    print(
        label,
        "with intact specimens",
        int((a == b).sum()),
        "improving exchanges",
        int((gap[x, y] < 0).sum()),
        "of",
        len(x),
    )
    print(
        "23/58 and 76/78 exchange costs", round(gap[22, 57], 4), round(gap[75, 77], 4)
    )


def main():
    out = Path(sys.argv[1]).resolve()
    out.mkdir(parents=True, exist_ok=True)
    positions = Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else None
    os.chdir(ROOT / "environment/assets")
    book = json.loads(Path("records.json").read_text())
    points = measure.survey(book["calibration"])
    payload = json.dumps(points.tolist(), separators=(",", ":")) + "\n"
    (out / "measurements.json").write_text(payload)
    print("Position digest", hashlib.sha256(payload.encode()).hexdigest(), flush=True)
    d, m = pair.discrepancies(pair.register(points), book)
    shape, scale = pair.morphology(points)
    prior = 1.5 * (shape + scale)
    cost = d + m + prior
    solution = pair.solve(cost)
    rows, photos = pair.certify(cost, solution)
    dual = rows[:, None] + (photos[pair.LEFT] + photos[pair.RIGHT])
    slack = cost - dual
    slack[pair.ROWS, solution] += 0.01
    assert slack.min() > -1e-7
    assert rows.sum() + photos.sum() - 0.89 - cost[pair.ROWS, solution].sum() > 1e-6
    print("Dual inequalities checked", slack.size)
    (out / "prices.json").write_text(
        json.dumps({"row": rows.tolist(), "photo": photos.tolist()}) + "\n"
    )
    # Only the diagnostics below use specimen identities.
    labels = np.sort(
        np.array(json.loads((ROOT / "tests/gt.json").read_text())["pairs"]) - 1, axis=1
    )
    left, right = labels.T
    truth = left * (359 - left) // 2 + right - left - 1
    assert np.array_equal(truth, solution)
    for label, c in [
        ("Full", cost),
        ("No midpoint", d + prior),
        ("No distance", m + prior),
        ("No morphology", d + m),
    ]:
        report(label, c, truth)
    swaps("Distances", d, truth)
    swaps("Both channels", d + m, truth)
    rank = (cost < cost[pair.ROWS, truth, None]).sum(1) + 1
    print("Worst local rank", int(rank.max()), "on record", int(rank.argmax() + 1))
    for n in [23, 29, 75, 76, 77]:
        k = n - 1
        print(
            "Record", n, "local rank", int(rank[k]), "cost", round(cost[k, truth[k]], 4)
        )
    for width in [0.018, 0.020, 0.022, 0.024, 0.030]:
        a, b = pair.morphology(points, scale_width=width)
        c = d + m + 1.5 * (a + b)
        print("Scale width", width, end=" ")
        report(" ", c, truth)
    for step in [1, 2, 3, 4]:
        q = step * np.rint(points / step)
        e, f = pair.discrepancies(pair.register(q), book)
        a, b = pair.morphology(q)
        report(f"Camera grid {step}", e + f + 1.5 * (a + b), truth)
    quick = simple(book["calibration"])
    a, b = pair.morphology(quick)
    e, f = pair.discrepancies(pair.register(quick), book)
    report("Single template", e + f + 1.5 * (a + b), truth)
    if positions is not None:
        source = np.asarray(json.loads(positions.read_text()))
        errors = np.linalg.norm(points - source, axis=2)
        print("Median, p90 camera error", np.percentile(errors, [50, 90]))
        for k in (2, 10, 3):
            print("Landmark", k, np.percentile(errors[:, k - 1], [50, 90]))
        print("Within 5 camera px", int((errors <= 5).sum()), "of", errors.size)


if __name__ == "__main__":
    main()
