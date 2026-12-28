"""Exact arithmetic: no floating-point angular boundary."""

import json
import sys
from pathlib import Path


def distinct(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate key")
    return obj


def reject(token):
    raise ValueError("not an integer")


def within(v, g):
    if not isinstance(v, list) or len(v) != 3:
        return False
    if any(type(x) is not int or abs(x) > 1_000_000 for x in v) or not any(v):
        return False
    dot = sum(x * y for x, y in zip(v, g))
    cross2 = sum(x*x for x in v) * sum(y*y for y in g) - dot*dot
    return 100 * cross2 <= dot*dot


def grade(path):
    try:
        if not path.is_file():
            return 0
        answer = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=distinct,
                            parse_constant=reject, parse_float=reject)
        gt = json.loads(Path(__file__).with_name("gt.json").read_text())
        if not isinstance(answer, dict) or answer.keys() != gt.keys():
            return 0
        return int(all(within(answer[key], g) for key, g in gt.items()))
    except (OSError, ValueError, RecursionError, OverflowError, MemoryError):
        return 0


if __name__ == "__main__":
    reward = grade(Path(sys.argv[1]))
    Path(sys.argv[2]).write_text(f"{reward}\n")
    Path(sys.argv[3]).write_text(json.dumps({"reward": reward}) + "\n")
