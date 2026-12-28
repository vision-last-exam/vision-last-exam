"""Find forced ray sources, then bound each query spectrum from public pixels."""

import itertools
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image


def load(root):
    manifest = json.loads((root / "scan.json").read_text())
    views = manifest["views"]
    pixels = np.stack([np.asarray(Image.open(root / name), dtype=np.int32) for name in views])
    shears = np.array([v["shear"] for v in views.values()])
    weights, group = np.unique([v["weights"] for v in views.values()], axis=0, return_inverse=True)
    return manifest["sites"], pixels // 16 * 8, shears, weights, group.ravel()


def upper_forms(weights, target):
    # Nonnegative combinations of w.I <= cap and -I <= 0 that bound target.I.
    # Only three active planes are needed in three dimensions.
    normals = np.vstack([weights, -np.eye(3)])
    for rows in itertools.combinations(range(len(normals)), 3):
        basis = normals[list(rows)]
        if abs(np.linalg.det(basis)) < 0.5:
            continue
        coef = np.linalg.solve(basis.T, target)
        if min(coef) > -1e-9:
            yield [(i, a) for i, a in zip(rows, coef) if i < len(weights) and a > 1e-9]


def observations(sites, images, shears, weights, group):
    # Axes: site, test depth z, view v, competing source depth k.
    x, y = np.array(list(sites.values())).T[:, :, None, None, None]
    z = np.arange(16)[None, :, None, None]
    k = np.arange(16)[None, None, None, :]
    dx, dy = shears.T[:, None, None, :, None]
    tx, ty = x + (z - 7) * dx, y + (z - 7) * dy
    measured = images[np.arange(len(group)), ty[..., 0], tx[..., 0]]
    # Every alternative voxel on this ray must also obey *all* other views.
    cx, cy = x + (z - k) * dx, y + (z - k) * dy
    caps = np.full((*cx.shape, len(weights)), np.inf)
    for image, (a, b), g in zip(images, shears, group):
        u, v = cx + (k - 7) * a, cy + (k - 7) * b
        assert min(u.min(), v.min()) >= 0 and max(u.max(), v.max()) < 512
        caps[..., g] = np.minimum(caps[..., g], image[v, u] + 7)
    separate = np.zeros_like(measured, dtype=float)
    coupled = np.zeros_like(separate)
    for g, w in enumerate(weights):
        use = group == g
        c = caps[:, :, use, :, :]
        bound = c[..., g].copy()
        separate[:, :, use] = np.where(z == k, -np.inf, bound).max(axis=-1)
        for form in upper_forms(weights, w):
            np.minimum(bound, sum(a * c[..., i] for i, a in form), out=bound)
        coupled[:, :, use] = np.where(z == k, -np.inf, bound).max(axis=-1)
    return measured, measured - separate, measured - coupled


def vertices(normals):
    triples = np.array(list(itertools.combinations(range(len(normals)), 3)))
    full = triples[np.abs(np.linalg.det(normals[triples])) > 0.5]
    return full, np.linalg.inv(normals[full])


def infer(measured, margins, weights, group, guard=1e-6):
    # A positive margin certifies that *no other* depth can reach this pixel.
    # The test voxel then owes a lower bound as well as its usual upper bound.
    upper = np.stack([measured[..., group == g].min(-1) + 7 for g in range(len(weights))], -1)
    lower = np.stack([np.where(margins[..., group == g] > guard,
                               measured[..., group == g], 0).max(-1)
                      for g in range(len(weights))], -1)
    normals = np.vstack([weights, -weights, np.eye(3), -np.eye(3)])
    rows, inv = vertices(normals)
    predictions, evidence = [], []
    for hi, lo in zip(upper, lower):
        limits = np.c_[hi, -lo, np.full((16, 3), 4095), np.zeros((16, 3))]
        points = np.einsum("tij,ztj->zti", inv, limits[:, rows])
        allowed = np.all(points @ normals.T <= limits[:, None] + 1e-6, axis=2)
        if not allowed.any(axis=1).all():
            raise ValueError("inconsistent ray bounds")
        totals = points.sum(-1)
        ceiling = np.where(allowed, totals, -np.inf).max(-1)
        floor = np.where(allowed, totals, np.inf).min(-1)
        depth = int(ceiling.argmax())
        gap = floor[depth] - np.delete(ceiling, depth).max()
        possible = points[depth, allowed[depth]]
        span = np.ptp(possible, axis=0)
        center = possible.min(0) + span / 2
        predictions.append([depth, *np.rint(center).astype(int).tolist()])
        brightest = possible[possible.sum(1).argmax()]
        evidence.append((gap, span.max(), np.count_nonzero(lo[depth]), *brightest))
    return predictions, np.array(evidence)


def main(root):
    sites, pixels, shears, weights, group = load(root)
    measured, _, margins = observations(sites, pixels, shears, weights, group)
    answers, evidence = infer(measured, margins, weights, group)
    if not ((evidence[:, 0] > 0).all() and (evidence[:, 1] <= 46).all()):
        raise ValueError("uncertified measurement")
    (root / "answer.json").write_text(json.dumps(dict(zip(sites, answers))) + "\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
