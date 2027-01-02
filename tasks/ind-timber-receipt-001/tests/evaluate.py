"""Exact offline evaluation. The report never echoes an expected or submitted label."""

import json
from pathlib import Path
import stat
import sys


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate key")
    return obj


def invalid_constant(_):
    raise ValueError("non-standard numeric constant")


def matches(answer, truth):
    if (
        type(answer) is not dict
        or answer.keys() != truth.keys()
        or answer["tag"] != truth["tag"]
    ):
        return False
    pt = answer["far"]
    if type(pt) is not list or len(pt) != 2 or any(type(n) is not int for n in pt):
        return False
    return sum((a - b) ** 2 for a, b in zip(pt, truth["far"])) <= 400


def assess(path, truth):
    try:
        info = path.lstat()
        if not stat.S_ISREG(info.st_mode) or not 0 < info.st_size <= 4096:
            return 0, "missing, empty or oversized answer"
        with path.open("rb") as src:
            data = src.read(4097)
        if len(data) > 4096:
            return 0, "oversized answer"
        answer = json.loads(
            data.decode("utf-8"),
            object_pairs_hook=unique_object,
            parse_constant=invalid_constant,
        )
        if matches(answer, truth):
            return 1, "correct"
        return 0, "incorrect answer or structure"
    except (OSError, ValueError, TypeError, RecursionError, OverflowError):
        return 0, "missing or malformed answer"


if __name__ == "__main__":
    attempt, reference, score_file, report_file = map(Path, sys.argv[1:])
    expected = json.loads(reference.read_text(encoding="utf-8"))
    score, reason = assess(attempt, expected)
    report = {"reward": score, "status": reason}
    report_file.write_text(json.dumps(report) + "\n", encoding="utf-8")
    score_file.write_text(str(score) + "\n", encoding="ascii")
