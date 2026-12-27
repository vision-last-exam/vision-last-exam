"""Strict, offline, order-invariant run matching. Only the joint result pays."""

import json
from pathlib import Path
import stat
import sys


# Indices of tests that must hold on the same prediction/reference pair.
COMPONENTS = {
    "onset": (0,), "offset": (1,), "timing": (0, 1),
    "localization": (2,), "heading": (3,),
    "timing_and_localization": (0, 1, 2), "joint": (0, 1, 2, 3),
}


def unique_object(pairs):
    d = dict(pairs)
    if len(d) != len(pairs):
        raise ValueError("duplicate key")
    return d


def submission(path, expected):
    if not stat.S_ISREG(path.lstat().st_mode):
        raise ValueError("expected a regular answer file")
    with path.open("rb") as f:
        raw = f.read(65537)
    if len(raw) > 65536:
        raise ValueError("answer too large")
    answer = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_object)
    if not isinstance(answer, dict) or answer.keys() != expected.keys():
        raise ValueError("expected exactly A through G")
    for runs in answer.values():
        if not isinstance(runs, list):
            raise ValueError("each clip needs a list of runs")
        for row in runs:
            if not (isinstance(row, list) and len(row) == 5 and all(type(x) is int for x in row)):
                raise ValueError("each run needs five integers")
            a, b, x, y, h = row
            if not (0 <= a <= 300 <= b < 600 and a < b and 0 <= x < 1280
                    and 0 <= y < 720 and 0 <= h < 360):
                raise ValueError("run outside the specified ranges or missing the query")
    return answer


def checks(p, g):
    angle = abs(p[4]-g[4])
    return (abs(p[0]-g[0]) <= 20, abs(p[1]-g[1]) <= 20,
            (p[2]-g[2])**2 + (p[3]-g[3])**2 <= 18**2,
            min(angle, 360-angle) <= 18)


def matches(table, components):
    """Maximum cardinality, not a greedy assignment or independent nearest labels."""
    owners = {}

    def place(i, seen):
        for j, results in enumerate(table[i]):
            if j in seen or not all(results[k] for k in components):
                continue
            seen.add(j)
            if j not in owners or place(owners[j], seen):
                owners[j] = i
                return True
        return False

    for i in range(len(table)):
        place(i, set())
    return len(owners)


def score(answer, expected):
    clips = {}
    for key, reference in expected.items():
        predicted = answer[key]
        table = [[checks(p, g) for g in reference] for p in predicted]
        clips[key] = {
            "reference": len(reference), "submitted": len(predicted),
            "count_correct": int(len(reference) == len(predicted)),
            **{name: matches(table, indices) for name, indices in COMPONENTS.items()},
        }
    totals = {k: sum(c[k] for c in clips.values()) for k in next(iter(clips.values()))}
    totals["clips"] = len(clips)
    totals["event_f1"] = 2*totals["joint"]/(totals["submitted"] + totals["reference"])
    reward = int(totals["submitted"] == totals["reference"] == totals["joint"])
    return {"reward": reward, "valid": True, "totals": totals, "clips": clips}


def main(answer_path, reward_path, report_path):
    expected = json.loads(Path(__file__).with_name("gt.json").read_text(encoding="utf-8"))
    try:
        report = score(submission(answer_path, expected), expected)
    except (ValueError, OSError, RecursionError) as exc:
        report = {"reward": 0, "valid": False, "error": str(exc)}
    reward_path.write_text(str(report["reward"]), encoding="ascii")
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
