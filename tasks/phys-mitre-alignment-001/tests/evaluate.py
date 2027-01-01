"""Grade the whole submission. Malformed answers receive zero reward."""

import json
import sys
from pathlib import Path
from decimal import Decimal
from fractions import Fraction


def invalid(*args):
    raise ValueError("invalid JSON value")


def unique(pairs):
    if len(dict(pairs)) != len(pairs):
        invalid()
    return dict(pairs)


def number(s):
    mantissa, _, exp = s.lower().partition("e")
    if sum(c.isdigit() for c in mantissa) > 100 or abs(int(exp or "0")) > 100:
        invalid()
    value = Fraction(Decimal(s))
    if abs(value) > 12:
        invalid()
    return value


def read(path):
    with path.open("rb") as stream:
        raw = stream.read(1048577)
    if len(raw) > 1048576:
        invalid()
    return json.loads(
        raw.decode("utf8"),
        object_pairs_hook=unique,
        parse_constant=invalid,
        parse_int=number,
        parse_float=number,
    )


def grade(answer, key):
    if type(answer) is not dict or answer.keys() != key.keys():
        invalid()
    if not all(type(v) is Fraction for v in answer.values()):
        invalid()
    errors = [abs(answer[k] - key[k]) for k in key]
    mse = sum(x * x for x in errors) / len(errors)
    passed = max(errors) <= Fraction(1, 10) and mse <= Fraction(1, 400)
    return {
        "reward": int(passed),
        "rms_degrees": float(mse) ** 0.5,
        "peak_degrees": float(max(errors)),
    }


def main():
    key = read(Path(__file__).with_name("gt.json"))
    out = Path(sys.argv[2])
    try:
        result = grade(read(Path(sys.argv[1])), key)
    except (ValueError, OSError, ArithmeticError, RecursionError):
        result = {"reward": 0, "error": "Missing or malformed answer"}
    (out / "report.json").write_text(json.dumps(result) + "\n")
    (out / "reward.txt").write_text(str(result["reward"]) + "\n")


if __name__ == "__main__":
    main()
