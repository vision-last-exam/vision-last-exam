"""A complete metadata-only guess, ignoring all pixel content."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory
import importlib.util

base = Path(__file__).resolve().parent
root = base.parents[1]
spec = importlib.util.spec_from_file_location("evaluate", root / "tests/evaluate.py")
grader = importlib.util.module_from_spec(spec)
spec.loader.exec_module(grader)
queries = json.loads((root / "environment/assets/rows.json").read_bytes())
files = sorted(queries)
guesses = []
for n in [2] * 6 + [3] * 7 + [4] * 4:
    group = {}
    for name in files[:n]:
        ys = queries[name]
        y = sum(ys) / 2 if len(ys) == 2 else ys[0] - 24
        group[name] = dict(
            flip=False,
            near="N" + name[1:],
            crossing=[215, y],
            rails=[[147, 185, 245, 283] if v < y else [147, 245, 185, 283] for v in ys],
        )
    guesses.append(dict(open_side="right", surveys=group))
    files = files[n:]
assert not files
with TemporaryDirectory() as d:
    p = Path(d) / "answer.json"
    p.write_text(json.dumps(guesses), encoding="utf8")
    report = grader.evaluate(root / "tests/gt.json", p)
    assert report["valid"] and report["reward"] == 0
    print("No-pixel score", report["reward"])
key = json.loads((root / "tests/gt.json").read_bytes())
print(
    "Matching numeric suffixes",
    sum(v["near"][1:] == k[1:] for g in key for k, v in g["surveys"].items()),
    "of 49",
)
