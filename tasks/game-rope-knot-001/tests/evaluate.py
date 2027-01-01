"""Exact grading for the single-rope task. Invalid submissions score zero."""
import json
import sys
from pathlib import Path


def unique_object(items):
    obj = dict(items)
    if len(obj) != len(items):
        raise ValueError("duplicate key")
    return obj


def reject_number(_):
    raise ValueError("expected a label")


def grade(path, truth):
    try:
        if not path.is_file():
            raise ValueError("missing answer")
        data = json.loads(
            path.read_text(encoding="utf-8"),
            object_pairs_hook=unique_object,
            parse_constant=reject_number,
            parse_float=reject_number,
        )
        if type(data) is dict and data.keys() == {"rope_knot_01"}:
            data = data["rope_knot_01"]
        if type(data) is not dict or data.keys() != truth.keys():
            raise ValueError("wrong rope keys")
        if any(type(v) is not str or v.lower() not in ("unknot", "knotted")
               for v in data.values()):
            raise ValueError("invalid label")
        ropes = {key: value.lower() for key, value in data.items()}
    except (OSError, ValueError, RecursionError, OverflowError):
        return {"reward": 0, "valid": False}

    correct = sum(ropes[key] == expected for key, expected in truth.items())
    return {"reward": int(correct == len(truth)), "valid": True,
            "ropes_correct": correct, "ropes_total": len(truth)}


if __name__ == "__main__":
    prediction, reward_file, report_file = map(Path, sys.argv[1:])
    truth = json.loads(Path(__file__).with_name("gt.json").read_text())
    report = grade(prediction, truth)
    report_file.write_text(json.dumps(report) + "\n")
    reward_file.write_text(str(report["reward"]) + "\n")
