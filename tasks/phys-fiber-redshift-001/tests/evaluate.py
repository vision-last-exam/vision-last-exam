"""Strict, inclusive decimal comparison to the catalog values."""
from decimal import Decimal
import json
from pathlib import Path
import sys


TOLERANCE = Decimal("0.00060")


def unique(items):
    obj = dict(items)
    if len(obj) != len(items) or any(k.strip() != k for k in obj):
        raise ValueError("Duplicate or noncanonical key")
    return obj


def reject(value):
    raise ValueError("Not a JSON number")


def load(path):
    if path.is_symlink() or not path.is_file() or path.stat().st_size > 65536:
        raise ValueError("Missing or oversized file")
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique,
                      parse_int=int, parse_float=Decimal, parse_constant=reject)


def evaluate(path):
    gt = load(Path(__file__).with_name("gt.json"))
    try:
        answer = load(path)
        if type(answer) is not dict or answer.keys() != gt.keys():
            return 0
        for key, (expected, center) in gt.items():
            pair = answer[key]
            if type(pair) is not list or len(pair) != 2:
                return 0
            slot, value = pair
            if type(slot) is not int or slot != expected:
                return 0
            if type(value) not in (Decimal, int) or not Decimal(value).is_finite():
                return 0
            # Only add/subtract on the short, fixed reference decimals, never
            # round a submitted number infinitesimally outside the interval.
            if not center - TOLERANCE <= value <= center + TOLERANCE:
                return 0
        return 1
    except (OSError, ValueError, ArithmeticError, RecursionError):
        return 0


if __name__ == "__main__":
    result = evaluate(Path(sys.argv[1]))
    Path(sys.argv[2]).write_text(f"{result}\n")
    Path(sys.argv[3]).write_text(json.dumps({"reward": result}) + "\n")
