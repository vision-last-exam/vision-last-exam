"""Check alternate witness orders, transposition and misalignment."""

from pathlib import Path
import json, sys
from collections import Counter


def count(row, shift=0):
    t = Counter()
    for x, y in row.values():
        other = y[shift:] + y[:shift]
        for (_, i), (_, j) in zip(x, other):
            t[i + j] += 1
    return [t["aa"], t["ff"], *sorted([t["af"], t["fa"]])]


root = Path(sys.argv[1])
path = root.parent / "readings.json"
if not path.is_file():
    path = Path(__file__).resolve().parents[1] / "solution/readings.json"
book = json.loads(path.read_text())
total = 0
for label, row in book.items():
    original = count(row)
    changed = count(row, 1)
    marginal = 0
    for v in row.values():
        marginal += min(sum(m == "a" for j, m in seq) for seq in v)
    print(
        label,
        "correct",
        original,
        "cyclic misalignment",
        changed,
        "upper bound from per-word marginals",
        marginal,
    )
    for sides in row.values():
        for subset in sides:
            for q in subset:
                old = q[1]
                q[1] = "a" if old == "f" else "f"
                total += count(row) != original
                q[1] = old
    assert count({s: t[::-1] for s, t in row.items()}) == original
print("Influential single changes", total)
assert total == 586
