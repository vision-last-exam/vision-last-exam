import json
import sys
from pathlib import Path


def unique_object(pairs):
    if len(dict(pairs)) != len(pairs):
        raise ValueError("duplicate key")
    return dict(pairs)


def score(pred, gt):
    if not isinstance(pred, dict) or pred.keys() != gt.keys():
        return {"reward": 0, "error": "Expected exactly the sheet IDs."}
    results = {}
    for key, expected in gt.items():
        values = pred[key]
        if (not isinstance(values, list)
                or not all(type(v) is int and 0 <= v <= 107 for v in values)
                or any(a >= b for a, b in zip(values, values[1:]))):
            return {"reward": 0, "error": f"Invalid frame list for {key}."}
        same_count = len(values) == len(expected)
        offsets = [abs(a - b) for a, b in zip(values, expected)] if same_count else None
        results[key] = {
            "count_correct": same_count,
            "absolute_errors": offsets,
            "exact": values == expected,
            "passed": same_count and all(d <= 1 for d in offsets),
        }
    passed = sum(r["passed"] for r in results.values())
    return {"reward": int(passed == len(gt)), "fraction_passed": passed / len(gt),
            "sheets": results}


if __name__ == "__main__":
    answer, logs = map(Path, sys.argv[1:])
    gt = json.loads(Path(__file__).with_name("gt.json").read_text())
    try:
        pred = json.loads(answer.read_text(encoding="utf-8"), object_pairs_hook=unique_object)
    except (OSError, ValueError, RecursionError):
        report = {"reward": 0, "error": "Missing or invalid JSON answer."}
    else:
        report = score(pred, gt)
    (logs / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    (logs / "reward.txt").write_text(str(report["reward"]) + "\n")
