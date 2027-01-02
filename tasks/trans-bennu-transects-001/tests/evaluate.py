import json
import sys
from decimal import Decimal
from fractions import Fraction
from pathlib import Path


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate key")
    return obj


def coord(x):
    if type(x) not in (Decimal, int) or not 0 <= x <= 1599:
        raise ValueError("coordinate")
    if 0 < x < Decimal("1e-17000"):
        return Fraction(1, 10**17000)
    return Fraction(x)


def grade(path):
    ref = json.loads(
        Path(__file__).with_name("gt.json").read_text(), parse_float=Decimal
    )
    errors = {}
    try:
        if path.stat().st_size > 16384:
            return False, {}
        pred = json.loads(
            path.read_text(encoding="utf8"),
            object_pairs_hook=unique,
            parse_float=Decimal,
        )
        if type(pred) != dict or pred.keys() != ref.keys():
            return False, {}
        for k, expected in ref.items():
            pts = pred[k]
            if type(pts) != list or len(pts) != 2:
                return False, {}
            dist = []
            for pt, truth in zip(pts, expected):
                if type(pt) != list or len(pt) != 2:
                    return False, {}
                dist.append(
                    sum((coord(x) - Fraction(y)) ** 2 for x, y in zip(pt, truth))
                )
            errors[k] = dist
    except (ValueError, TypeError, OSError, ArithmeticError, RecursionError):
        return False, {}
    correct = [k for k, v in errors.items() if max(v) <= 256]
    return len(correct) >= 21, dict(
        correct=correct,
        distances={k: [float(d) ** 0.5 for d in v] for k, v in errors.items()},
    )


if __name__ == "__main__":
    pred, reward, report = map(Path, sys.argv[1:])
    ok, details = grade(pred)
    report.write_text(json.dumps(dict(passed=ok, **details), indent=2))
    reward.write_text(str(int(ok)) + "\n")
