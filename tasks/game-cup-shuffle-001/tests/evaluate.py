"""Exact grading for the cup shuffle task. Invalid submissions score zero."""
import json
import sys
from pathlib import Path


def unique_object(items):
    obj = dict(items)
    if len(obj) != len(items):
        raise ValueError("duplicate key")
    return obj


def reject_number(_):
    raise ValueError("expected an integer")


def unwrap(obj, key):
    if type(obj) is not dict or obj.keys() != {key}:
        raise ValueError("invalid wrapper")
    return obj[key]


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
        slots = unwrap(data, "greyscale_noplaque_video_v4")
        if type(slots) is not dict or slots.keys() != truth.keys():
            raise ValueError("wrong clip keys")
        if any(type(n) is not int or not 1 <= n <= 10 for n in slots.values()):
            raise ValueError("invalid slot")
    except (OSError, ValueError, RecursionError, OverflowError):
        return {"reward": 0, "valid": False}

    correct = sum(slots[key] == expected for key, expected in truth.items())
    return {"reward": int(correct == len(truth)), "valid": True,
            "slots_correct": correct, "slots_total": len(truth)}


if __name__ == "__main__":
    prediction, reward_file, report_file = map(Path, sys.argv[1:])
    truth = json.loads(Path(__file__).with_name("gt.json").read_text())
    report = grade(prediction, truth)
    report_file.write_text(json.dumps(report) + "\n")
    reward_file.write_text(str(report["reward"]) + "\n")
