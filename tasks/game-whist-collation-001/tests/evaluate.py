"""Exact schema, strict integer types and binary reward."""
import json
from pathlib import Path
import sys


def reject(_):
    raise ValueError("Disallowed JSON value")


def unique(pairs):
    if len(pairs) != len(dict(pairs)):
        raise ValueError("Repeated object key")
    return dict(pairs)


def grade(expected, given):
    if type(expected) is not type(given):
        raise ValueError("Wrong type")
    if type(expected) is list:
        if len(expected) != len(given):
            raise ValueError("Wrong length")
        return sum(grade(a, b) for a, b in zip(expected, given))
    if type(expected) is dict:
        if expected.keys() != given.keys():
            raise ValueError("Wrong fields")
        return sum(grade(value, given[k]) for k, value in expected.items())
    return int(expected != given)


def evaluate(path):
    ref = json.loads(Path(__file__).with_name("gt.json").read_text("utf-8"))
    if path.is_symlink() or not path.is_file():
        raise ValueError("Missing answer")
    with path.open("rb") as stream:
        data = stream.read(1_048_577)
    if len(data) > 1_048_576:
        raise ValueError("Oversize answer")
    sol = json.loads(data.decode("utf-8"), object_pairs_hook=unique,
                     parse_constant=reject, parse_float=reject)
    errors = grade(ref, sol)
    missed = {}
    for d, (a, b) in enumerate(zip(ref["boards"], sol["boards"]), 1):
        by_field = {k: grade(a[k], b[k]) for k in a}
        if any(by_field.values()):
            missed[d] = by_field
    return {"reward": int(errors == 0), "wrong_entries": errors,
            "correct_boards": len(ref["boards"]) - len(missed),
            "wrong_by_board_and_field": missed}


if __name__ == "__main__":
    target = Path(sys.argv[2])
    target.mkdir(parents=True, exist_ok=True)
    try:
        report = evaluate(Path(sys.argv[1]) / "answer.json")
    except (OSError, ValueError, OverflowError, RecursionError, TypeError):
        report = {"reward": 0, "error": "Missing, malformed or invalid submission"}
    (target / "report.json").write_text(json.dumps(report) + "\n", encoding="utf-8")
    (target / "reward.txt").write_text(str(report["reward"]) + "\n", encoding="utf-8")
