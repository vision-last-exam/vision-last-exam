"""Replay the three submitted maps and exercise the actual verifier."""
import json
import subprocess
import sys
import tempfile
from collections import Counter
from fractions import Fraction
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage
from scipy.spatial import cKDTree

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
GT = json.loads((ROOT / "tests/gt.json").read_text())
checks = []


def matrix(lines):
    return np.array([list(row) for row in lines], dtype=int)


def lines(a):
    return ["".join(map(str, row)) for row in a]


def check(name, obj, expected=0):
    with tempfile.TemporaryDirectory() as tmp:
        file = Path(tmp) / "answer.json"
        if obj is not None:
            file.write_bytes(obj if isinstance(obj, bytes) else json.dumps(obj).encode())
        subprocess.run([sys.executable, "-B", str(ROOT / "tests/evaluate.py"), str(file), tmp], check=True)
        report = json.loads((Path(tmp) / "report.json").read_text())
        assert report["reward"] == int((Path(tmp) / "reward.txt").read_text()) == expected, name
        checks.append(name)


def score(pred, ref, classes):
    pairs = Counter(zip(ref[ref > 0].tolist(), pred[ref > 0].tolist()))
    values = [Fraction(pairs[k, k], sum(n for pair, n in pairs.items() if k in pair)) for k in classes]
    mean = sum(values) / len(values)
    print("IoUs", [round(float(v), 6) for v in values], "mean", round(float(mean), 6))
    return min(values) >= Fraction(7, 10) and mean >= Fraction(17, 20)


def nearest(field):
    im = np.asarray(Image.open(ROOT / f"environment/assets/{field}_seeds.png"))
    labels, n = ndimage.label(im > 0)
    centers = np.rint(ndimage.center_of_mass(im > 0, labels, range(1, n + 1))).astype(int)
    xy = np.indices((256, 320)).reshape(2, -1).T * 4 + 2
    idx = cKDTree(centers).query(xy)[1]
    return lines(im[tuple(centers.T)][idx].reshape(256, 320))


def main():
    y = matrix(GT["B"])
    check("reference", GT, 1)
    check("reordered keys", dict(B=GT["B"], A=GT["A"]), 1)
    check("missing", None)
    check("empty", {})
    check("duplicate", b'{"A":1,' + json.dumps(GT).encode()[1:])
    check("encoding", bytes([255]))
    check("size", json.dumps(GT).encode() + b" " * 1048576)
    check("nonfinite", dict(GT, B=float("nan")))
    check("extra key", dict(GT, extra=0))
    check("missing key", dict(A=GT["A"]))
    check("short array", dict(GT, B=GT["B"][:-1]))
    for tag, row in [("short", "0"*319), ("class", "2"*320), ("type", [0]*320), ("unicode", "０"*320)]:
        check(tag, dict(GT, B=[row]+GT["B"][1:]))
    check("blank map", {f: ["0"*320]*256 for f in GT})
    check("majority", {"A": ["3"*320]*256, "B": ["8"*320]*256})
    check("ignored positions", {f: [r.replace("0", "4") for r in GT[f]] for f in GT}, 1)
    check("swap", dict(GT, B=lines(np.where((y == 4) | (y == 5), 9-y, y))))
    check("nearest seed", {f: nearest(f) for f in GT})
    for q, feld, reward in [(198, 0, 1), (199, 0, 0), (198, 966, 1), (198, 967, 0)]:
        z = y.copy()
        quartz = np.flatnonzero(y == 5)
        z.flat[quartz[:q]] = 0
        if feld:
            z.flat[quartz[:6]] = 4
            z.flat[np.flatnonzero(y == 4)[:feld]] = 0
        assert score(z, y, [4, 5, 8]) == reward
        check(f"boundary {q} {feld}", dict(GT, B=lines(z)), reward)
    maps = []
    for i in range(1, 4):
        obj = json.loads((HERE / f"trial-{i}.json").read_text())
        check(f"trial {i}", obj)
        print("Trial", i)
        assert score(matrix(obj["A"]), matrix(GT["A"]), [2, 3, 4, 5])
        z = matrix(obj["B"])
        assert not score(z, y, [4, 5, 8])
        print("B (reference, prediction)", Counter(zip(y[y > 0].tolist(), z[y > 0].tolist())))
        maps.append(z)
    shared = (y == 4) & np.all(np.stack(maps) == 5, axis=0)
    labels, n = ndimage.label(shared, np.ones((3, 3)))
    sizes = np.bincount(labels.ravel())[1:]
    order = np.argsort(-sizes) + 1
    assert n == 5 and sorted(sizes.tolist()) == [12, 19, 57, 110, 241]
    for ids in [order[:1], order[1:2], order[:2]]:
        omit = np.isin(labels, ids)
        print("Retrospective exclusion of", omit.sum(), "samples")
        results = [score(z, np.where(omit, 0, y), [4, 5, 8]) for z in maps]
        assert results == [False, False, len(ids) == 2]
    assert len(checks) == 27
    print(len(checks), "verifier checks passed")


if __name__ == "__main__":
    main()
