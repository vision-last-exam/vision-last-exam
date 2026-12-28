"""Strict binary verifier. Only decimal endpoints derived from GT are computed."""

from decimal import Decimal
import json
from pathlib import Path
import sys


def unique_object(pairs):
    obj = {}
    for key, value in pairs:
        if key != key.strip() or key in obj:
            raise ValueError("invalid key")
        obj[key] = value
    return obj


def nonfinite(token):
    raise ValueError(token)


def parse(data):
    return json.loads(data, parse_float=Decimal, parse_constant=nonfinite,
                      object_pairs_hook=unique_object)


def number(x):
    return type(x) is int or (type(x) is Decimal and x.is_finite())


def array(x, length):
    return type(x) is list and len(x) == length


def matches(answer, gt):
    if type(answer) is not dict or answer.keys() != gt.keys():
        return False
    ties = answer["ties"]
    if not array(ties, len(gt["ties"])) or not all(type(i) is int for i in ties):
        return False
    if ties != gt["ties"]:
        return False
    loc = answer["locations"]
    if not array(loc, len(gt["locations"])):
        return False
    for pair, target in zip(loc, gt["locations"]):
        if not array(pair, 2):
            return False
        for x, ref in zip(pair, target):
            if not number(x) or not ref - 12 <= x <= ref + 12:
                return False
    directions = answer["bearings"]
    if not array(directions, len(gt["bearings"])):
        return False
    for deg, ref in zip(directions, gt["bearings"]):
        if not number(deg) or not 0 <= deg < 360:
            return False
        if not any(ref + d - 6 <= deg <= ref + d + 6 for d in (-360, 0, 360)):
            return False
    return True


def evaluate(path):
    gt = parse(Path(__file__).with_name("gt.json").read_text(encoding="utf-8"))
    try:
        if not path.is_file() or path.is_symlink():
            return 0
        with path.open("rb") as fh:
            data = fh.read(65537)
        if len(data) > 65536:
            return 0
        return int(matches(parse(data.decode("utf-8")), gt))
    except (OSError, ValueError, ArithmeticError, RecursionError):
        return 0


if __name__ == "__main__":
    workspace, log = map(Path, sys.argv[1:])
    reward = evaluate(workspace / "answer.json")
    log.mkdir(parents=True, exist_ok=True)
    (log / "report.json").write_text(json.dumps({"reward": reward}) + "\n")
    (log / "reward.txt").write_text(f"{reward}\n")
