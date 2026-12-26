"""Recompute the trial table and run 34 controls through the actual verifier."""

import copy
import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GT = json.loads((ROOT / "tests/gt.json").read_text())
ANSWERS = json.loads((ROOT / "authoring/trials.json").read_text())


def measure(rows, radius=11):
    locations = poses = 0
    missed = []
    for index, (r, g) in enumerate(zip(rows, GT, strict=True), 1):
        if r[0] != g[0] or math.dist(r[1:3], g[1:3]) > radius:
            missed.append(index)
            continue
        locations += 1
        delta = abs(r[4] - g[4])
        poses += int(r[3] == g[3] and min(delta, 360 - delta) <= 22)
    return locations, poses, missed


def boundary(locations=15, poses=12, shift=11, angle=22):
    rows = copy.deepcopy(GT)
    for i, r in enumerate(rows):
        r[1] += shift if r[1] < 256 else -shift
        r[4] = (r[4] + angle) % 360
        if i >= locations:
            r[0] = "C" if r[0] != "C" else "D"
        if i >= poses:
            r[3] ^= 1
    return rows


def controls():
    yield "reference", json.dumps(GT), 1
    for i, raw in enumerate([None, "", "{}", "[]", "[NaN, Infinity]",
                             '{"A":null,"A":[]}', json.dumps(GT) + " " * 1048576,
                             "[1e999]"]):
        yield f"malformed or missing {i}", raw, 0
    for label, rows, expected in [
        ("inclusive limits", boundary(), 1),
        ("14 locations", boundary(14, 14), 0),
        ("11 poses", boundary(18, 11), 0),
        ("all mirrors reversed", boundary(18, 0), 0),
        ("shift 11.01", boundary(shift=11.01), 0),
        ("angle 22.01", boundary(angle=22.01), 0),
        ("wrap through zero", boundary(18, 18, 0, -22), 1),
        ("repeated grain", [GT[0]] * 18, 0),
        ("transposed", [[k, y, x, m, t] for k, x, y, m, t in GT], 0),
        ("short", GT[:-1], 0),
        ("long", GT + GT[:1], 0),
    ]:
        yield label, json.dumps(rows), expected
    for col, value in [(0, "a"), (1, True), (1, 512), (2, -1),
                       (3, False), (3, 1.0), (4, 360), (4, -1)]:
        rows = copy.deepcopy(GT)
        rows[0][col] = value
        yield f"invalid field {col} = {value!r}", json.dumps(rows), 0
    for name, expected in [("manual_candidates", 0), ("posthoc_combination", 1),
                           ("source_reconstruction", 1)]:
        print(name, measure(ANSWERS[name]))
        yield name, json.dumps(ANSWERS[name]), expected
    for i, rows in enumerate(ANSWERS["blind"], 1):
        print(f"Trial {i}", measure(rows), "locations at 44 px", measure(rows, 44)[0])
        yield f"trial {i}", json.dumps(rows), 0


def main():
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        path = folder / "answer.json"
        for count, (name, raw, expected) in enumerate(controls(), 1):
            log = folder / str(count)
            log.mkdir()
            path.unlink(missing_ok=True)
            if raw is not None:
                path.write_text(raw, encoding="utf-8")
            subprocess.run([sys.executable, "-B", str(ROOT / "tests/evaluate.py"),
                            str(path), str(log)], check=True)
            report = json.loads((log / "report.json").read_text())
            reward = int((log / "reward.txt").read_text())
            if reward != expected or report["reward"] != expected:
                raise ValueError((name, expected, report))
    print(f"{count} checks passed")


if __name__ == "__main__":
    main()
