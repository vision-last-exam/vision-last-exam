"""Exact offline evaluation. The report never echoes an expected or submitted label."""

import json
from pathlib import Path
from decimal import Decimal, InvalidOperation, localcontext
import stat
import sys

SPAN_TOLERANCE = Decimal("5")


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate key")
    return obj


def invalid_constant(_):
    raise ValueError("non-standard numeric constant")


def matches(answer, truth):
    if not isinstance(answer, dict) or set(answer) != {"span"}:
        return False
    v = answer["span"]
    if (
        not isinstance(v, list)
        or len(v) != 3
        or any(
            not isinstance(x, Decimal) or not x.is_finite() or abs(x) > 2000 for x in v
        )
    ):
        return False
    with localcontext() as ctx:
        ctx.prec = 8300
        squared_error = sum((x - y) ** 2 for x, y in zip(v, truth["span"]))
        return squared_error <= SPAN_TOLERANCE ** 2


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
            parse_float=Decimal,
            parse_int=Decimal,
        )
        if matches(answer, truth):
            return 1, "correct"
        return 0, "incorrect answer or structure"
    except (
        OSError,
        ValueError,
        TypeError,
        RecursionError,
        OverflowError,
        InvalidOperation,
        ArithmeticError,
    ):
        return 0, "missing or malformed answer"


if __name__ == "__main__":
    attempt, reference, score_file, report_file = map(Path, sys.argv[1:])
    expected = json.loads(
        reference.read_text(encoding="utf-8"), parse_float=Decimal, parse_int=Decimal
    )
    score, reason = assess(attempt, expected)
    report = {"reward": score, "status": reason}
    report_file.write_text(json.dumps(report) + "\n", encoding="utf-8")
    score_file.write_text(str(score) + "\n", encoding="ascii")
