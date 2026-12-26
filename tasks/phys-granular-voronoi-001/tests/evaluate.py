"""Offline exact comparison with bounded, strict parsing of untrusted answers."""
import json
import os
from pathlib import Path
import stat
import sys


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate key")
    return obj


def reject_constant(_):
    raise ValueError("non-finite constant")


def read_answer(path):
    flags = os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW
    with os.fdopen(os.open(path, flags), "rb") as stream:
        if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
            raise ValueError("regular file required")
        data = stream.read(65537)
    if len(data) > 65536:
        raise ValueError("answer too large")
    return json.loads(data.decode("utf-8"), object_pairs_hook=unique_object,
                      parse_constant=reject_constant)


def evaluate(truth, path):
    try:
        answer = read_answer(path)
        if type(answer) is not dict or answer.keys() != truth.keys():
            raise ValueError("root keys")
        order, gaps = answer["ordered_clips"], answer["gap_frames"]
        if (type(order) is not list or len(order) != 12 or
                any(type(v) is not str for v in order) or len(set(order)) != 12 or
                type(gaps) is not list or len(gaps) != 11 or
                any(type(v) is not int or not 5 <= v <= 16 for v in gaps)):
            raise ValueError("invalid order or blackout counts")
        correct = {
            "ordered_clips": sum(a == b for a, b in zip(order, truth["ordered_clips"])),
            "gap_frames": sum(abs(a-b) <= 1 for a, b in zip(gaps, truth["gap_frames"])),
        }
        for section in ("terminal_positions", "neighbor_changes"):
            got, expected = answer[section], truth[section]
            if type(got) is not dict or got.keys() != expected.keys():
                raise ValueError("section keys")
            count = 0
            for name, target in expected.items():
                row = got[name]
                if type(row) is not list or len(row) != 2 or any(type(v) is not int for v in row):
                    raise ValueError("invalid row")
                count += int(row == target)
            correct[section] = count
        passed = all(correct[key] == len(rows) for key, rows in truth.items())
        return {"reward": int(passed), "correct": correct}
    except (OSError, ValueError, OverflowError, RecursionError):
        return {"reward": 0, "error": "missing or malformed answer"}


if __name__ == "__main__":
    gt, pred, reward, report = map(Path, sys.argv[1:])
    result = evaluate(json.loads(gt.read_text(encoding="utf-8")), pred)
    report.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    reward.write_text(str(result["reward"]) + "\n", encoding="ascii")
    print(json.dumps(result))
