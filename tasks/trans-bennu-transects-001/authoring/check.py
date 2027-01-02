"""Run from any directory. No source products needed."""

import hashlib
import json
import math
import runpy
from pathlib import Path
from tempfile import TemporaryDirectory

import cv2
import numpy as np

root = Path(__file__).resolve().parents[1]
grade = runpy.run_path(str(root / "tests/evaluate.py"))["grade"]
gt = json.loads((root / "tests/gt.json").read_text())
keys = [f"P{i:02}" for i in range(1, 25)]
assert sorted(gt) == keys
assets = root / "environment/assets"
assert len(list(assets.iterdir())) == 25
assert cv2.imread(str(assets / "atlas.png"), -1).shape == (1600, 1600)
for key in keys:
    z = cv2.imread(str(assets / (key + ".png")), -1)
    assert z.dtype == np.uint16 and z.shape == (3, 257)
    assert 0 < z.min() < z.max() < 65535
    assert abs(math.dist(*gt[key]) - 256) < 0.00015
with TemporaryDirectory() as d:
    path = Path(d) / "answer.json"
    assert grade(path) == (False, {})

    def test(data):
        path.write_text(data if isinstance(data, str) else json.dumps(data))
        return grade(path)

    assert len(test(gt)[1]["correct"]) == 24
    blind = {k: [[671.5, 799.5], [927.5, 799.5]] for k in keys}
    assert test(blind)[1]["correct"] == []
    flipped = {k: gt[k][::-1] for k in keys[:3]}
    boundary = gt | flipped
    assert test(boundary)[0]
    assert not test(boundary | {"P04": gt["P04"][::-1]})[0]
    for i in (0, 1):
        p = json.loads(json.dumps(boundary))
        p["P04"][i][0] = round(p["P04"][i][0] + 16, 4)
        assert test(p)[0]
        p["P04"][i][0] += 1e-8
        assert not test(p)[0]
    for v in [True, None, "42", float("inf"), float("nan"), -1, 1600]:
        assert test(gt | {"P01": [[v, 0], [1, 1]]}) == (False, {})
    for data in [
        "{",
        "[]",
        json.dumps(gt) + " " * 16384,
        '{"P01":null,' + json.dumps(gt)[1:],
        gt | {"extra": []},
        gt | {"P02": [[]]},
        flipped,
    ]:
        assert test(data) == (False, {})
    for p in sorted((root / "authoring").glob("evaluations.json")):
        evidence = json.loads(p.read_text())
        for name, digest in evidence["sha256"].items():
            assert hashlib.sha256((root / name).read_bytes()).hexdigest() == digest
        for r in evidence["trials"]:
            passed, report = test(r["prediction"])
            assert passed == r["passed"] and report["correct"] == r["correct"]
            print(r["model"], len(report["correct"]), int(passed))
print("Checks passed. Fixed centerline without imagery scored 0/24.")
