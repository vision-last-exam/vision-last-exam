"""Offline, all-sites-or-nothing verifier."""

import json
import sys
from pathlib import Path


def strict_object(pairs):
    result = {}
    for key, value in pairs:
        if key != key.strip() or key in result:
            raise ValueError("invalid key")
        result[key] = value
    return result


def reject(token):
    raise ValueError("not an integer")


def evaluate(path):
    truth = json.loads(Path(__file__).with_name("gt.json").read_text(encoding="utf-8"))
    try:
        pred = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=strict_object,
                          parse_float=reject, parse_constant=reject)
        if type(pred) is not dict or not pred or pred.keys() != truth.keys():
            raise ValueError("invalid sites")
        for row in pred.values():
            if (type(row) is not list or len(row) != 4
                    or any(type(v) is not int for v in row)
                    or not 0 <= row[0] <= 15
                    or any(not 0 <= v <= 4095 for v in row[1:])):
                raise ValueError("invalid measurements")
    except (OSError, ValueError, RecursionError, OverflowError):
        return {"reward": 0, "valid": False}
    correct = sum(pred[key][0] == row[0]
                  and all(abs(a - b) <= 24 for a, b in zip(pred[key][1:], row[1:]))
                  for key, row in truth.items())
    return {"reward": int(correct == len(truth)), "valid": True, "correct_sites": correct}


if __name__ == "__main__":
    workspace, logs = map(Path, sys.argv[1:])
    logs.mkdir(parents=True, exist_ok=True)
    report = evaluate(workspace / "answer.json")
    (logs / "report.json").write_text(json.dumps(report) + "\n")
    (logs / "reward.txt").write_text(str(report["reward"]) + "\n")
