"""Reproduce the order and jersey ablations using the public solver."""

import json
import sys
from pathlib import Path

task = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(task / "solution"))
from reconstruct import solve

diagnostics = {}
prediction = solve(task / "environment/assets", diagnostics=diagnostics)
truth = json.loads((task / "tests/gt.json").read_bytes())


def support(rects):
    return {(x, y) for l, t, r, b in rects for y in range(t, b) for x in range(l, r)}


errors = {
    k: len(support(v) ^ support(truth["redactions"][k]))
    for k, v in prediction["redactions"].items()
}
print("mask differences", sum(errors.values()), "maximum", max(errors.values()))
assert max(errors.values()) <= 8
for key in truth:
    if key not in ("redactions", "radiance"):
        assert prediction[key] == truth[key]

for w, (paths, signs) in diagnostics["paths"].items():
    errors = [
        (k, i, x)
        for k, path in paths.items()
        for i, x in enumerate(path, 1)
        if truth["order"][k][f"frame_{i}"] != x
    ]
    print(
        w,
        "misplaced snapshots",
        errors,
        "incorrect signs",
        [k for k in signs if signs[k] != truth["reflections"][k]],
    )
for margin in (0, 2, 4):
    print("template margin", margin, "top two", diagnostics[margin])
print(
    "profile-only mismatches",
    [k for k, v in diagnostics["profiles"].items() if truth["final_lineup"][k] != v],
)
