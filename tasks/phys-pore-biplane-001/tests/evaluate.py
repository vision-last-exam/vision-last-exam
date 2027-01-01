"""Exact offline evaluation. The report never echoes an expected or submitted label."""

import json
from pathlib import Path
from decimal import Decimal, InvalidOperation, localcontext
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
    if not isinstance(answer, dict) or set(answer) != {"rotation"}:
        return False
    q = answer["rotation"]
    if (
        not isinstance(q, list)
        or len(q) != 4
        or not all(isinstance(x, Decimal) and x.is_finite() for x in q)
    ):
        return False
    g = truth["rotation"]
    with localcontext() as ctx:
        ctx.prec = 16600
        n = sum(x * x for x in q)
        if n < Decimal("0.25") or n > 4:
            return False
        return sum(x * y for x, y in zip(q, g)) ** 2 >= Decimal(
            "0.998097349"
        ) * n * sum(x * x for x in g)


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
