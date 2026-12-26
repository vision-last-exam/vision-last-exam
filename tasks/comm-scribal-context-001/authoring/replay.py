"""Replay the published answer arrays and reviewer-only sensitivity tests."""

import json
import runpy
from pathlib import Path

HERE = Path(__file__).resolve().parent
TESTS = HERE.parent / "tests"
judge = runpy.run_path(str(TESTS / "judge.py"))
allowed = judge["allowed"]
truth = json.loads((TESTS / "gt.json").read_text())
trials = json.loads((HERE / "trials.json").read_text())

# Page A occupies rows 1-4, page B occupies rows 5-8. Positions are 1-based.
four = {(1, 7), (1, 12), (3, 4), (5, 11)}
five = four | {(5, 9)}
six = five | {(1, 14)}
nine = six | {(6, 8), (6, 9), (6, 10)}


def equal(a, b, groups):
    return a == b or any(a in group and b in group for group in groups)


def cost(line, answer, *, free=(), omit=(), merge=(), codes_only=False, wide=False):
    """Re-optimize after each change. Extra entries always cost one."""
    previous = list(range(len(answer) + 1))
    for j, options in enumerate(allowed[line - 1], 1):
        key = line, j
        deletion = int(key not in free and key not in omit)
        current = [previous[0] + deletion]
        for k, candidate in enumerate(answer, 1):
            loss = 0 if key in free else 1
            for target in options:
                if equal(candidate[2], target[2], merge):
                    pairs = [(candidate[i], target[i]) for i in (0, 1, 3, 4)]
                    groups = ("un", "ct", "eo") if wide else ()
                    errors = sum(not equal(a, b, groups) for a, b in pairs)
                    loss = min(loss, 0 if codes_only else 0.5 * errors)
            current.append(min(previous[k] + deletion, current[-1] + 1,
                               previous[k - 1] + loss))
        previous = current
    return previous[-1]


def report(label, **settings):
    totals = [sum(cost(i, row, **settings) for i, row in enumerate(x, 1))
              for x in trials]
    print(label, *totals)


def expand_positions():
    # Only the combined stress tests use a two-letter radius. Recover the
    # original base strings from the documented derivation table.
    text = (HERE.parent / "solution" / "derivation.md").read_text()
    records = [s.split("|") for s in text.splitlines()
               if s.startswith("|") and s.split("|")[1].isdigit()]
    assert len(records) == len(truth)
    for row, expected, variants in zip(records, truth, allowed):
        base = row[6]
        for j, entry in enumerate(expected):
            if entry[2] not in "MV":
                continue
            def contexts(pos, radius):
                return [("__" + base[:k])[-2:] + entry[2] + (base[k:] + "__")[:2]
                        for k in range(max(0, pos-radius), min(len(base), pos+radius)+1)]
            pos, = [k for k in range(len(base)+1)
                    if contexts(k, 0) == [entry] and contexts(k, 1) == variants[j]]
            variants[j] = contexts(pos, 2)


if __name__ == "__main__":
    assert judge["judge"](truth, truth)
    assert len(trials) == 3 and sum(map(len, truth)) == 81
    for n, answer in enumerate(trials, 1):
        costs = [cost(i, row) for i, row in enumerate(answer, 1)]
        assert costs == [judge["distance"](x, y) / 2 for x, y in zip(answer, allowed)]
        assert not judge["judge"](answer, truth)
        print("Trial", n, costs, "total", sum(costs), "best one-line waiver",
              sum(costs) - max(costs))
    report("Omit B1 #9", omit={(5, 9)})
    report("Five waivers", free=five)
    report("Six waivers", free=six)
    report("Nine waivers", free=nine)
    report("Codes only", codes_only=True)
    report("M/U", merge=("MU",))
    report("M/V", merge=("MV",))
    expand_positions()
    report("Combined + four omissions", wide=True, merge=("MV", "CE"), omit=four)
    report("Combined + five omissions", wide=True, merge=("MV", "CE"), omit=five)
