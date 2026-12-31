"""Restore the specimen register from the public workspace alone."""

import json
from pathlib import Path

import numpy as np
from measure import survey
from scipy.optimize import linprog
from scipy.sparse import coo_matrix

LEFT, RIGHT = np.triu_indices(180, 1)
ROWS = np.arange(90)
ACTIVE = np.array([k for k in range(13) if k not in (1, 9)])


def register(points):
    z = points[..., 0] + 1j * points[..., 1]
    return 480 * (z - z[:, 1:2]) / (z[:, 9:10] - z[:, 1:2])


def morphology(points, scale_width=0.02, shape_width=10.0):
    """Compare all-junction fits separately from the surveyor's two-point pose."""
    z = points[..., 0] + 1j * points[..., 1]
    centered = z - z.mean(axis=1, keepdims=True)
    size = np.linalg.norm(centered, axis=1)
    template = register(points).mean(0)
    angle = np.angle(centered @ (template - template.mean()).conj())
    aligned = centered * (np.exp(-1j * angle) * size.mean() / size)[:, None]
    shape_gap = abs(aligned[LEFT] - aligned[RIGHT])
    size_gap = (size[LEFT] - size[RIGHT]) / size.mean()
    shape = np.log1p((shape_gap / shape_width) ** 2).sum(axis=1)
    scale = np.log1p((size_gap / scale_width) ** 2)
    return shape, scale


def discrepancies(positions, records):
    """Compare the two channels in registered pixels, one landmark at a time."""
    distances = np.asarray(records["differences"])
    midpoints = np.asarray(records["midpoints"])
    asymmetry = np.zeros((len(ROWS), len(LEFT)))
    symmetric = np.zeros_like(asymmetry)
    for k in ACTIVE:
        a, b = positions[LEFT, k], positions[RIGHT, k]
        err = abs(a - b) - distances[:, k, None]
        asymmetry += np.log1p((err / 4) ** 2)
        mean = (a + b) / 2
        for axis, obs in enumerate([mean.real, mean.imag]):
            err = obs - midpoints[:, k, axis, None]
            symmetric += np.log1p((err / 4) ** 2)
    return asymmetry, symmetric


def price(cost):
    """Solve a restricted LP and check the dual against every omitted triple."""
    # Subtract row and photo offsets. Every valid solution uses all of them.
    base = cost.min(axis=1)
    flat = cost - base[:, None]
    best = flat.min(axis=0)
    offsets = np.full(180, np.inf)
    np.minimum.at(offsets, LEFT, best / 2)
    np.minimum.at(offsets, RIGHT, best / 2)
    flat -= offsets[LEFT] + offsets[RIGHT]
    reduced = flat
    pool = np.zeros_like(flat, dtype=bool)
    for _ in range(40):
        # Admit cheap alternatives both per record and per photograph.
        pool[ROWS[:, None], reduced.argpartition(25, axis=1)[:, :25]] = True
        ranks = np.full((180, 180), np.inf)
        ranks[LEFT, RIGHT] = ranks[RIGHT, LEFT] = reduced.min(axis=0)
        a = np.arange(180)[:, None]
        b = ranks.argpartition(18, axis=1)[:, :18]
        l, r = np.minimum(a, b), np.maximum(a, b)
        edge = l * (359 - l) // 2 + r - l - 1
        pool[reduced.argmin(axis=0)[edge], edge] = True
        row, col = np.where(pool)
        vertices = np.r_[row, 90 + LEFT[col], 90 + RIGHT[col]]
        matrix = coo_matrix(
            (np.ones(vertices.size), (vertices, np.tile(np.arange(len(row)), 3))),
            shape=(270, len(row)),
        ).tocsc()
        lp = linprog(flat[pool], A_eq=matrix, b_eq=np.ones(270), method="highs-ds")
        if not lp.success:
            raise RuntimeError(lp.message)
        y = lp.eqlin.marginals
        reduced = flat - y[:90, None] - (y[90 + LEFT] + y[90 + RIGHT])
        if reduced.min() >= -1e-7:
            # Reprice in the original units. Minimize over all pairs on
            # each row to remove any negative slack from roundoff.
            photos = offsets + y[90:]
            rows = (cost - (photos[LEFT] + photos[RIGHT])).min(axis=1)
            return row, col, lp.x, rows, photos
    raise RuntimeError("No global LP bound")


def solve(cost):
    row, col, x, _, _ = price(cost)
    if np.max(np.abs(np.rint(x) - x)) > 1e-6:
        raise ValueError("Fractional relaxation")
    choice = col[x > 0.5]
    assert np.array_equal(row[x > 0.5], ROWS)
    assert np.array_equal(np.sort(np.r_[LEFT[choice], RIGHT[choice]]), np.arange(180))
    return choice


def certify(cost, choice, bonus=0.01):
    """Charge each chosen triple extra, then lower-bound all alternatives."""
    raised = cost.copy()
    raised[ROWS, choice] += bonus
    _, _, _, rows, photos = price(raised)
    # Every different assignment contains at most 89 of the charged triples.
    lower = rows.sum() + photos.sum() - 89 * bonus
    optimum = cost[ROWS, choice].sum()
    margin = lower - optimum
    assert margin > 1e-6, (optimum, lower)
    print(f"Total cost {optimum:.8f}, lower bound for alternatives {lower:.8f}")
    return rows, photos


def main():
    records = json.loads(Path("records.json").read_text())
    points = survey(records["calibration"])
    radial, midpoint = discrepancies(register(points), records)
    shape, scale = morphology(points)
    cost = radial + midpoint + 1.5 * (shape + scale)
    choice = solve(cost)
    certify(cost, choice)
    pairs = np.column_stack([LEFT[choice] + 1, RIGHT[choice] + 1])
    Path("answer.json").write_text(json.dumps({"pairs": pairs.tolist()}) + "\n")


if __name__ == "__main__":
    main()
