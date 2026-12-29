"""Check strict shape, all channels and inclusive exact decimal limits."""

import json
import sys
from collections import Counter
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "tests"))
from evaluate import grade, parse

gt_path = root / "tests" / "gt.json"
gt = parse(gt_path.read_text())
data = json.loads(gt_path.read_text())
count = Counter()


def test(answer, expected, gold=gt):
    txt = (
        answer if isinstance(answer, str) else json.dumps(answer, separators=(",", ":"))
    )
    result = grade(txt, gold)
    assert result["reward"] == expected, (txt[:100], expected)
    count[expected] += 1


test(data, 1)
test(dict(reversed(list(data.items()))), 1)
for text in (
    "null",
    "[]",
    "{}",
    "",
    "not JSON",
    '{"R01":false,' + json.dumps(data)[1:],
    '{"R01":null,' + json.dumps(data)[1:],
    json.dumps(data).replace("R01", " R01"),
):
    test(text, 0)
for key, group in data.items():
    test({k: v for k, v in data.items() if k != key}, 0)
    test({**data, " " + key: group}, 0)
    test({**data, key: group[1:]}, 0)
    test({**data, key: [*group, group[-1]]}, 0)
    test({**data, key: group[::-1]}, 0)
    test({**data, key: [row[::-1] for row in group]}, 0)
    test({**data, key: group[1:] + group[:1]}, 0)
    for j in range(2):
        for bad in (None, True, {}, [], str(group[0][j]), -151, 151, 1e-13):
            x = group[0].copy()
            x[j] = bad
            test({**data, key: [x, *group[1:]]}, 0)
        for i, row in enumerate(group):
            old = row[j]
            row[j] = old - (11 if old > 0 else -11)
            test(data, 0)
            row[j] = old
    for bad_shape in ([0], [0, 0, 0], {"clear": 0, "black": 0}, None):
        test({**data, key: [bad_shape, *group[1:]]}, 0)
fixed = {"R": [[0, 0] for _ in range(10)]}
zero = parse(json.dumps(fixed))
for i in range(2):
    for sign in (1, -1):
        row = [[0, 0] for _ in range(10)]
        row[0][i] = 10 * sign
        test({"R": row}, 1, zero)
        row[0][i] = 10.000000000001 * sign
        test({"R": row}, 0, zero)
        for x in row:
            x[i] = 3.5 * sign
        test({"R": row}, 1, zero)
        row[0][i] = 3.500000000001 * sign
        test({"R": row}, 0, zero)
for bad in ("NaN", "Infinity", "-Infinity", "1e400", "1e-400", "9" * 401):
    test(json.dumps(fixed).replace("0", bad, 1), 0, zero)
print(f"{count[1]} positive and {count[0]} negative scoring controls passed.")
