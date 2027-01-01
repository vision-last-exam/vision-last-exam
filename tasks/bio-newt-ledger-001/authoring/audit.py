"""Compare every pair drawn from different surveys. Requires OpenCV and NumPy."""

import json
import csv
import sys
from pathlib import Path
from itertools import combinations, product
from PIL import Image
import cv2 as cv
import numpy as np


def describe(a, kind):
    g = cv.cvtColor(a, cv.COLOR_RGB2GRAY)
    if kind == "sift":
        alg = cv.SIFT_create(nfeatures=230, contrastThreshold=0.025)
    else:
        alg = cv.ORB_create(nfeatures=350, edgeThreshold=10, fastThreshold=10)
    k, d = alg.detectAndCompute(g, None)
    return np.float32([x.pt for x in k]), d


def scores(pair, bf):
    (x, d), (y, e) = pair
    if d is None or e is None or len(e) < 2:
        return [0] * 6
    r = bf.knnMatch(d, e, k=2)
    a = np.array([[i.queryIdx, i.trainIdx] for i, j in r])
    ratio = np.array([i.distance / max(j.distance, 1e-6) for i, j in r])
    out = []
    for thr in (0.64, 0.75, 0.85):
        p = a[ratio < thr]
        hits = 0
        if len(p) >= 3:
            u, m = cv.estimateAffinePartial2D(
                x[p[:, 0]],
                y[p[:, 1]],
                method=cv.RANSAC,
                ransacReprojThreshold=5.0,
                maxIters=250,
            )
            if m is not None:
                hits = int(m.sum())
        out.extend([len(p), hits])
    return out


def run(assets, root):
    with (assets / "surveys.csv").open() as f:
        survey = {int(i): int(j) for i, j, _ in list(csv.reader(f))[1:]}
    edges = [
        (i, j) for i, j in combinations(sorted(survey), 2) if survey[i] != survey[j]
    ]
    print("cross-survey pairs", len(edges), flush=True)
    refs = json.loads((root / "tests/gt.json").read_text())["groups"]
    gold = {e for a in refs for e in combinations(a, 2)}
    print("expected positive pairs", len(gold))
    assert gold <= set(edges)
    x, y, z = np.array(
        [
            tuple(q)
            for q in combinations(sorted(survey), 3)
            if len({survey[t] for t in q}) == 3
        ]
    ).T
    print("cross-survey triples", len(x))
    (triple,) = [q for q in refs if len(q) == 3]
    tx, ty, tz = sorted(triple)
    target = (x == tx) & (y == ty) & (z == tz)
    assert target.sum() == 1
    for kind in ["sift", "orb"]:
        desc = {}
        for i in survey:
            desc[i] = [
                describe(
                    np.array(Image.open(assets / f"E{i:03}{s}.webp").convert("RGB")),
                    kind,
                )
                for s in "ab"
            ]
        table = []
        matcher = cv.BFMatcher(cv.NORM_L2 if kind == "sift" else cv.NORM_HAMMING)
        for i, j in edges:
            table.append(
                np.max(
                    [scores((a, b), matcher) for a, b in product(desc[i], desc[j])],
                    axis=0,
                )
            )
        for n, v in enumerate(np.array(table).T):
            ordered = sorted(zip(-v, edges))
            picked = set(x[1] for x in ordered[: len(gold)])
            where = [
                (i + 1, e, int(-val)) for i, (val, e) in enumerate(ordered) if e in gold
            ]
            print(
                kind,
                [0.64, 0.75, 0.85][n // 2],
                "inliers" if n % 2 else "good",
                "hits",
                len(gold & picked),
                "of",
                len(gold),
                "true edge ranks",
                where,
                flush=True,
            )

            matrix = np.zeros((len(survey) + 1,) * 2)
            matrix[tuple(np.array(edges).T)] = v
            a, b, c = matrix[x, y], matrix[x, z], matrix[y, z]
            weakest = np.minimum(a, np.minimum(b, c))
            for method, u in [
                ("sum", a + b + c),
                ("two", a + b + c - weakest),
                ("min", weakest),
                ("product", (1 + a) * (1 + b) * (1 + c)),
            ]:
                t = u[target][0]
                print(
                    "triangle",
                    kind,
                    n,
                    method,
                    "better",
                    int((u > t).sum()),
                    "tied",
                    int((u == t).sum()),
                    "winner",
                    tuple(int(vv[u.argmax()]) for vv in [x, y, z]),
                    flush=True,
                )


if __name__ == "__main__":
    cv.setNumThreads(1)
    run(Path(sys.argv[1]), Path(__file__).resolve().parents[1])
