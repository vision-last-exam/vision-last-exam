"""Counterfactual test of a documented intermediate reading, not another blind trial."""

import contextlib
import io
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "solution"))
from recover import decode, solve

cycles = [
    [12, 112],
    [20, 220, 224, 32, 22, 222, 199, 192],
    [63, 163],
    [180, 189],
    [242, 252, 251, 250, 244],
    [243, 254],
]


def with_errors(groups):
    base = decode()
    candidate = base[:]
    for group in groups:
        for a, b in zip(group, group[1:] + group[:1]):
            candidate[a - 1] = base[b - 1]
    with contextlib.redirect_stdout(io.StringIO()):
        return solve(candidate)


if __name__ == "__main__":
    for j, cycle in enumerate(cycles):
        print("One cycle", cycle, with_errors([cycle]))
    print("All six", with_errors(cycles))
    print("All except the eight-way cycle", with_errors(cycles[:1] + cycles[2:]))
