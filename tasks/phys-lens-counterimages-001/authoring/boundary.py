"""Format, ordering and distance-boundary unit tests for the verifier."""

from copy import deepcopy
from pathlib import Path
import sys, json
from itertools import permutations

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
from evaluate import check


def run():
    gt = json.loads((ROOT / "tests/gt.json").read_text())
    right = {k: [[i, round(x), round(y)] for i, x, y in rows] for k, rows in gt.items()}
    passed = []

    def payload(obj):
        return json.dumps(obj).encode()

    def probe(obj, expected=0, g=gt):
        raw = obj if isinstance(obj, bytes) else payload(obj)
        assert check(raw, g) == expected, (obj, expected)
        passed.append(expected)

    probe(right, 1)
    probe(dict(reversed(list(right.items()))), 1)
    probe(payload(right).ljust(8192, b" "), 1)
    probe(payload(right).ljust(8193, b" "))
    for d in permutations(right["D"]):
        for e in permutations(right["E"]):
            probe({**right, "D": list(d), "E": list(e)}, 1)
    import random

    choices = random.Random(42)
    for _ in range(200):
        trial = deepcopy(right)
        for v in trial.values():
            choices.shuffle(v)
        probe(trial, 1)
    for k in right:
        probe({i: v for i, v in right.items() if i != k})
        probe({**right, k: right[k][1:]})
        probe({**right, k: right[k] + right[k][:1]})
        probe({**right, k: [None] + right[k][1:]})
        probe({**right, k: ["xy"] + right[k][1:]})
        probe({**right, k: [right[k][0] + [0]] + right[k][1:]})
        probe({**right, k: [right[k][0][:-1]] + right[k][1:]})
        dup = deepcopy(right)
        dup[k][1] = dup[k][0][:]
        probe(dup)
        for bad in [True, False, -1, 1024, None, "1", float(right[k][0][-1])]:
            invalid = deepcopy(right)
            invalid[k][0][-1] = bad
            probe(invalid)
        swap = deepcopy(right)
        swap[k][0][-2:], swap[k][1][-2:] = swap[k][1][-2:], swap[k][0][-2:]
        probe(swap)
    for key in "ABCDE":
        for bad in [True, False, "1", 0, 14, float(right[key][0][0]), right[key][1][0]]:
            invalid = deepcopy(right)
            invalid[key][0][0] = bad
            probe(invalid)
    for key in "ABC":
        invalid = deepcopy(right)
        invalid[key][0][0] = next(
            i for i in range(1, 14) if i not in [r[0] for r in right[key]]
        )
        probe(invalid)
    other = deepcopy(right)
    other["E"][0][0] = other["D"][0][0]
    probe(other)
    probe({**right, "extra": []})
    probe(b'{"A":[],' + payload(right)[1:])
    probe(b'{"\\u0041":[],' + payload(right)[1:])
    probe(payload(right) + b"{}")
    probe(b"\xff\xfe")
    # A synthetic shift isolates exact boundary behavior without modifying GT.
    shifted = deepcopy(gt)
    _, x, y = right["A"][0]
    shifted["A"][0][1:] = [x + 4.5, y]
    probe(right, 1, shifted)
    shifted["A"][0][1:] = [x + 4.50001, y]
    probe(right, 0, shifted)
    shifted["A"][0][1:] = [x + 3.25, y + 3.25]
    probe(right, 0, shifted)
    shifted = deepcopy(gt)
    shifted["A"][0][1:] = shifted["B"][0][1:]
    dup = deepcopy(right)
    dup["A"][0][1:] = dup["B"][0][1:]
    probe(dup, 0, shifted)
    print(
        len(passed),
        "checks passed,",
        sum(passed),
        "acceptances and",
        len(passed) - sum(passed),
        "rejections.",
    )


if __name__ == "__main__":
    run()
