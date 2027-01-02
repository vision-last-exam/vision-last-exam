"""Evaluate one complete trajectory in the supplied, fixed floor frame."""
from decimal import Decimal, DecimalException, localcontext
import json
from pathlib import Path
import sys


def reject_constant(_):
    raise ValueError("Invalid JSON constant")


def unique_keys(items):
    obj = dict(items)
    if len(obj) != len(items):
        raise ValueError("Duplicate JSON key")
    return obj


def read(path):
    return json.loads(
        path.read_text(encoding="utf-8"),
        parse_float=Decimal, parse_int=Decimal,
        parse_constant=reject_constant, object_pairs_hook=unique_keys,
    )


def grade(pred, truth):
    if type(pred) is not dict or set(pred) != {"heels_mm"}:
        raise ValueError("Expected just heels_mm")
    points = pred["heels_mm"]
    if type(points) is not list or len(points) != len(truth):
        raise ValueError("Expected 48 pairs")
    with localcontext() as ctx:
        # Compare squared distances before taking square roots for diagnostics.
        ctx.prec = 80
        squared = []
        for point, ref in zip(points, truth):
            if (type(point) is not list or len(point) != 2 or
                    any(type(c) is not Decimal or not c.is_finite() for c in point)):
                raise ValueError("Expected two finite numbers per pair")
            if any(abs(c) > 10**8 for c in point):
                return {"reward": 0, "reason": "Position beyond course limits"}
            squared.append(sum((a - b) ** 2 for a, b in zip(point, ref)))
        total, worst = sum(squared), max(squared)
        ok = total <= len(points) * 135**2 and worst <= 270**2
        return {
            "reward": int(ok),
            "rms_mm": float((total / len(points)).sqrt()),
            "max_mm": float(worst.sqrt()),
            "worst_footfall": 12 + squared.index(worst),
            "outside_270_mm": [12 + i for i, d in enumerate(squared) if d > 270**2],
        }


def main():
    pred, logs = map(Path, sys.argv[1:])
    truth = read(Path(__file__).with_name("gt.json"))["heels_mm"]
    assert len(truth) == 48
    try:
        result = grade(read(pred), truth)
    except (OSError, ValueError, DecimalException, RecursionError, OverflowError):
        result = {"reward": 0, "reason": "Missing or invalid answer"}
    text = json.dumps(result, allow_nan=False)
    (logs / "report.json").write_text(text + "\n")
    (logs / "reward.txt").write_text(str(result["reward"]) + "\n")
    print(text)


if __name__ == "__main__":
    main()
