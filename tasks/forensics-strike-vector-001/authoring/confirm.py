"""Independent record check and higher-resolution fracture validation.
Pass the folder containing 3D_meshes.zip and the release metadata CSV.
"""

import csv
import json
from pathlib import Path
import re
import sys
import zipfile

from scipy.spatial import cKDTree
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "solution"))
from infer import facets, solve, rank, direct


def verify(p, d):
    order = json.loads((p / "authoring/source_order.json").read_text())
    src = list(csv.DictReader(next(d.glob("*.csv")).open()))
    indexed = {r["file_name"]: r for r in src}
    assert len(indexed) == len(src) == 137
    assert sorted(order) == sorted(r["file_name"] for r in src if r["class"] == "Blank")
    ids = [re.findall(r"\d+", f)[:2] for f in order]
    pairs = []
    for i, x in enumerate(ids):
        for j, y in enumerate(ids[:i]):
            if x != y:
                continue
            a, b = [indexed[order[id]] for id in (i, j)]
            assert sorted((a["preservation"], b["preservation"])) == [
                "Distal",
                "Proximal",
            ]
            assert a["raw_material"] == b["raw_material"] and a["type"] == b["type"]
            print("Same recorded strike", x, j + 1, i + 1, a["type"], a["raw_material"])
            pairs.append(
                [j + 1, i + 1] if b["preservation"] == "Proximal" else [i + 1, j + 1]
            )
    assert sorted(pairs) == json.loads((p / "tests/gt.json").read_text())["pairs"]
    return order


def surface(z, f):
    # Read the raw point sample. Verify the archived principal frame.
    with z.open("3D_meshes/" + f) as stream:
        count = None
        for line in stream:
            if line.startswith(b"element vertex"):
                count = int(line.split()[-1])
            if line.strip() == b"end_header":
                break
        x = (
            np.frombuffer(stream.read(count * 12), dtype="<f4")
            .astype(float)
            .reshape(-1, 3)
        )
    x = x - x.mean(0)
    Q = np.array(json.loads(Path(__file__).with_name("frames.json").read_text())[f])
    assert np.allclose(np.abs(Q.T @ np.linalg.eigh(x.T @ x)[1][:, ::-1]), np.eye(3))
    assert np.linalg.det(Q) > 0.999999
    x = x @ Q
    return x - (x.min(0) + x.max(0)) / 2


def raw_fit(fs, z, order, row, cache):
    k, l, flip, cor, ratio, gap, area, i, j = row

    def patch(n):
        if n not in cache:
            k, _, h, p, c, T, q, span, a = fs[n]
            x = surface(z, order[k - 1])
            # Only here do we locate this local relief patch in absolute
            # scanner depth. Intersect small cylinders with the raw point set.
            dim = "xy".index(fs[n][1][0])
            uv = [(dim + 1) % 3, (dim + 2) % 3]
            sign = 1 if fs[n][1].endswith("hi") else -1
            nb = cKDTree(x[:, uv]).query_ball_point(p[:, uv], h * 0.72)
            offsets = [
                sign * np.max(sign * x[r, dim]) - p[t, dim]
                for t, r in enumerate(nb)
                if len(r)
            ]
            shift = np.eye(3)[dim] * np.median(offsets)
            p = p + shift
            c = c + shift
            take = cKDTree(p).query(x, k=1, distance_upper_bound=h)[0] < h
            cache[n] = (x[take] - c) @ T
        return cache[n]

    a = patch(i)
    b = patch(j) * [flip, -flip, -1]
    # Cross-check full-resolution relief after a common tangent-plane correction.
    xy = a[:, :2]
    dist, idx = cKDTree(b[:, :2]).query(xy)
    mask = dist < 0.08
    if mask.sum() < 32:
        return (k, l, 0, 0, 0)
    X = np.column_stack((np.ones(len(xy)), xy))
    delta = a[:, 2] - b[idx, 2]
    for _ in range(3):
        slope = np.linalg.lstsq(X[mask], delta[mask], rcond=None)[0]
        residual = np.abs(X @ slope - delta)
        mask = mask & (residual <= np.quantile(residual[mask], 0.95))
    norms = dist < 0.08
    zpair = np.column_stack((a[:, 2], b[idx, 2]))
    R = zpair - X @ np.linalg.lstsq(X[mask], zpair[mask], rcond=None)[0]
    corr = np.corrcoef(R[mask].T)[0, 1]
    return (
        k,
        l,
        int(norms.sum()),
        round(float(np.median(residual[norms])), 5),
        round(float(corr), 4),
    )


def main(d, p):
    order = verify(p, d)
    fs = facets(p / "environment/assets")
    best, rows = rank(solve(fs), fs)
    truth = json.loads((p / "tests/gt.json").read_text())["pairs"]
    assert sorted([sorted(q) for q in best]) == sorted([sorted(q) for q in truth])
    for scale in [1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 5.0]:
        recovered = direct(p / "environment/assets", fs, best, rows, scale)
        assert recovered == truth
    cache = {}
    with zipfile.ZipFile(d / "3D_meshes.zip") as z:
        for score, row in rows[:8]:
            print(
                "fragment IDs, supported vertices, median discrepancy (mm), correlation",
                round(float(score), 3),
                fs[row[-2]][1],
                fs[row[-1]][1],
                raw_fit(fs, z, order, row, cache),
                flush=True,
            )


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(__file__).resolve().parents[1])
