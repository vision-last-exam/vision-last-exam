"""Strict, offline comparison of the maximum reversal and donor identities."""

import json
import sys
from pathlib import Path


def reject_constant(_):
    raise ValueError("non-JSON constant")


def unique_object(items):
    obj = {}
    for key, value in items:
        if key in obj:
            raise ValueError("duplicate key")
        obj[key] = value
    return obj


def read_pairs(path):
    if not path.is_file():
        raise ValueError("missing file")
    data = json.loads(path.read_text(encoding="utf-8"), parse_constant=reject_constant,
                      object_pairs_hook=unique_object)
    if not isinstance(data, dict) or set(data) != {"reversal"}:
        raise ValueError("expected a reversal object")
    pairs = data["reversal"]
    if not isinstance(pairs, list) or len(pairs) != 2:
        raise ValueError("expected two presses")
    for pair in pairs:
        if not isinstance(pair, list) or len(pair) != 2:
            raise ValueError("expected [press, donor]")
        press, donor = pair
        if type(press) is not int or not 1 <= press <= 10:
            raise ValueError("invalid press")
        if not isinstance(donor, str) or len(donor) != 1 or donor not in "TIMRL":
            raise ValueError("invalid donor")
    if pairs[0][0] == pairs[1][0]:
        raise ValueError("presses must be distinct")
    return sorted(pairs)


def grade(path, truth):
    try:
        prediction = read_pairs(path)
    except (ValueError, OSError, RecursionError, OverflowError):
        return {"reward": 0, "status": "invalid or missing answer"}
    return {"reward": int(prediction == truth),
            "correct_presses": len(dict(prediction).keys() & dict(truth).keys()),
            "correct_donors_at_correct_presses": sum(pair in truth for pair in prediction)}


if __name__ == "__main__":
    prediction_path, reward_path, report_path = map(Path, sys.argv[1:])
    gt = read_pairs(Path(__file__).with_name("gt.json"))
    report = grade(prediction_path, gt)
    report_path.write_text(json.dumps(report) + "\n")
    reward_path.write_text(str(report["reward"]) + "\n")
