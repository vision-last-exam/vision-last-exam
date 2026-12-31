"""Score all pours. Only the diagnostic magnitudes are converted to floats."""

import json
import os
import stat
import sys
from decimal import Decimal, localcontext
from pathlib import Path

TOLERANCE = 18
LIMIT = 65536


def number(token):
    # Astronomical exponents can overflow the Decimal constructor. Beyond
    # this limit they signify zero, a sub-resolution value of known sign,
    # or a value above 1000, even with a file-sized mantissa.
    mantissa, _, power = token.lower().partition("e")
    if power:
        digits = power.lstrip("+-").lstrip("0")
        e = int(digits or "0") if len(digits) <= 6 else 1000000
        token = mantissa + "e" + str(-e if power.startswith("-") else e)
    return Decimal(token)


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate key")
    return obj


def reject(_):
    raise ValueError("non-finite number")


def read(path):
    fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
    with os.fdopen(fd, "rb") as f:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise ValueError("expected a regular file")
        raw = f.read(LIMIT + 1)
    if len(raw) > LIMIT:
        raise ValueError("file too large")
    obj = json.loads(
        raw.decode("utf-8"),
        object_pairs_hook=unique,
        parse_int=number,
        parse_float=number,
        parse_constant=reject,
    )
    if type(obj) is not dict or not obj:
        raise ValueError("expected an object of pour IDs")
    if any(type(v) is not Decimal or not 0 <= v <= 1000 for v in obj.values()):
        raise ValueError("expected numbers in [0, 1000] mL")
    return obj


def grade(answer, truth):
    if answer.keys() != truth.keys():
        raise ValueError("expected exactly the specified pour IDs")
    tolerance = Decimal(str(TOLERANCE))
    items = {}
    for name, target in truth.items():
        estimate = answer[name]
        # Compare directly to exact closed endpoints. Computing the error
        # first at the default decimal precision could round away a miss.
        with localcontext() as ctx:
            ctx.prec = max(LIMIT, -target.as_tuple().exponent) + 10
            low = target - tolerance
            high = target + tolerance
        items[name] = dict(
            predicted_ml=float(estimate),
            target_ml=float(target),
            abs_error_ml=float(abs(estimate - target)),
            at_boundary=estimate in (low, high),
            within_tolerance=low <= estimate <= high,
        )
    correct = sum(item["within_tolerance"] for item in items.values())
    errors = [item["abs_error_ml"] for item in items.values()]
    return dict(
        valid_format=True,
        items=items,
        correct_points=correct,
        total_points=len(truth),
        continuous_score=correct / len(truth),
        mean_abs_error_ml=sum(errors) / len(truth),
        max_abs_error_ml=max(errors),
        reward=int(correct == len(truth)),
    )


def main():
    prediction, reference, reward, report = map(Path, sys.argv[1:])
    truth = read(reference)
    if truth.keys() != {f"q{i:02d}" for i in range(len(truth))}:
        raise ValueError("invalid reference IDs")
    try:
        result = grade(read(prediction), truth)
    except (ValueError, OSError, ArithmeticError, RecursionError) as exc:
        result = dict(
            valid_format=False,
            error=str(exc)[:160],
            items={},
            correct_points=0,
            total_points=len(truth),
            continuous_score=0.0,
            reward=0,
        )
    report.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    reward.write_text(str(result["reward"]) + "\n")


if __name__ == "__main__":
    main()
