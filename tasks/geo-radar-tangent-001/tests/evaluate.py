"""Score the surveyed line ID, including exact-valued decimal encodings."""
import json
import sys
from decimal import Decimal
from pathlib import Path


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate key")
    return obj


def reject(s):
    raise ValueError("non-finite number")


def evaluate(answer):
    data = json.loads(
        answer.read_bytes().decode("utf-8"),
        object_pairs_hook=unique, parse_constant=reject,
        parse_float=Decimal, parse_int=Decimal,
    )
    if type(data) is not dict or set(data) != {"line"}:
        raise ValueError("expected one field")
    y = data["line"]
    grid = range(1, 23)
    if type(y) is not Decimal or y not in grid:
        raise ValueError("invalid line ID")
    gt = json.loads(Path(__file__).with_name("gt.json").read_bytes())
    return {"reward": int(y == gt["line"]), "submitted_line": int(y)}


def main(answer, reward, report):
    try:
        result = evaluate(answer)
    except (ValueError, TypeError, ArithmeticError, RecursionError, OSError):
        result = {"reward": 0, "invalid_answer": True}
    report.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    reward.write_text(str(result["reward"]) + "\n", encoding="ascii")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
