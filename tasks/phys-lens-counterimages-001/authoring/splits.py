"""Resample where each feature is observed. All draws use the same sky field.

The scored prompt is fixed before this diagnostic and is never replaced.
Only the public seed array changes inside the solver.
"""

from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "solution"), str(ROOT / "tests")]
import invert
from evaluate import check


def all_centers(data):
    h = data["fields"]["606"]["header"]
    d = data["design"]
    r, dec0 = np.deg2rad([h["CRVAL1"], h["CRVAL2"]])
    cd = np.array([[h["CD1_1"], h["CD1_2"]], [h["CD2_1"], h["CD2_2"]]])
    centers = {}
    for key, world in data["sky_deg"].items():
        ra, dec = np.deg2rad(world)
        a = np.cos(dec) * np.sin(ra - r)
        b = np.cos(dec0) * np.sin(dec) - np.sin(dec0) * np.cos(dec) * np.cos(ra - r)
        c = np.sin(dec0) * np.sin(dec) + np.cos(dec0) * np.cos(dec) * np.cos(ra - r)
        xy = (
            np.linalg.solve(cd, np.rad2deg([a / c, b / c]))
            + [h["CRPIX1"], h["CRPIX2"]]
            - 1
        )
        _, k, j = map(int, key.split("."))
        centers["ABCDE"[j - 1], d["ids"].index(k) + 1] = (xy - [d["x"], d["y"]])[::-1]
    return centers


def partition(centers, labels):
    seeds = np.rint([centers[v, i] for i, v in enumerate(labels, 1)]).astype(int)
    truth = {
        v: [
            [i, *centers[v, i]]
            for i, w in enumerate(labels, 1)
            if v != w and (v, i) in centers
        ]
        for v in "ABCDE"
    }
    return seeds, truth


def one(img, seeds, truth):
    invert.SEEDS = seeds
    try:
        with np.errstate(invalid="raise", divide="raise"):
            result = invert.predict(img)
    except (
        FloatingPointError,
        IndexError,
        RuntimeError,
        ValueError,
        np.linalg.LinAlgError,
    ) as exc:
        return 0, 0, [str(exc)]
    missed = []
    for v, rows in truth.items():
        predicted = {i: np.asarray([x, y]) for i, x, y in result[v]}
        for i, x, y in rows:
            if i not in predicted or np.linalg.norm(predicted[i] - [x, y]) > 4.5:
                missed.append(f"{v}{i}")
    return check(json.dumps(result).encode(), truth), 33 - len(missed), missed


def main():
    meta = json.loads((ROOT / "authoring/provenance.json").read_text())
    ctr = all_centers(meta)
    old = invert.SEEDS
    base, gt = partition(ctr, meta["design"]["seed_views"])
    np.testing.assert_array_equal(base, old)
    original = json.loads((ROOT / "tests/gt.json").read_text())
    for k in gt:
        np.testing.assert_allclose(original[k], gt[k], rtol=0, atol=1e-7)
    print(
        "Solver SHA256",
        sha256((ROOT / "solution/invert.py").read_bytes()).hexdigest(),
        flush=True,
    )
    image = invert.read_image(ROOT / "environment/assets")
    rng = np.random.default_rng(20261229)
    rows = []
    try:
        for index in range(40):
            while True:
                labels = rng.permutation(list("AAAABBBBCCCCC"))
                if labels[invert.SKIP] != "B":
                    break
            result = one(image, *partition(ctr, labels))
            rows.append(result)
            print(index + 1, "".join(labels), *result, flush=True)
    finally:
        invert.SEEDS = old
    print(
        "Passes",
        sum(r[0] for r in rows),
        "/",
        len(rows),
        "hits",
        sum(r[1] for r in rows),
        "/",
        len(rows) * 33,
    )


if __name__ == "__main__":
    main()
