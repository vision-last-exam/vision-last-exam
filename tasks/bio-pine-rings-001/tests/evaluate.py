"""Strict, offline binary grading. The intervals are derived in authoring/."""

import json
from pathlib import Path
import stat
import sys


def unique(pairs):
    values = dict(pairs)
    if len(values) != len(pairs):
        raise ValueError("duplicate JSON key")
    return values


def read_submission(path):
    if not stat.S_ISREG(path.lstat().st_mode):
        raise ValueError("not a regular file")
    with path.open("rb") as stream:
        data = stream.read(4097)
    if len(data) > 4096:
        raise ValueError("oversize submission")
    obj = json.loads(data.decode("utf-8-sig"), object_pairs_hook=unique)
    if not isinstance(obj, dict) or set(obj) != {"order", "radii"}:
        raise ValueError("unexpected fields")
    order, radii = obj["order"], obj["radii"]
    if not isinstance(order, str) or sorted(order) != list("ABCD"):
        raise ValueError("invalid order")
    if not isinstance(radii, dict) or set(radii) != set("ABCD"):
        raise ValueError("expected four radii")
    if any(type(x) is not int or x < 0 for x in radii.values()):
        raise ValueError("expected nonnegative integers")
    return order, radii


def evaluate(path):
    gt = json.loads(Path(__file__).with_name("gt.json").read_text())
    try:
        order, radii = read_submission(path)
    except (OSError, ValueError, RecursionError):
        return {"valid_format": False, "reward": 0}

    ranking = order == gt["order"]
    hits = sum(lo <= radii[k] <= hi for k, (lo, hi) in gt["ranges"].items())
    return {
        "valid_format": True,
        "correct_order": ranking,
        "correct_radii": hits,
        "reward": int(ranking and hits == 4),
    }


if __name__ == "__main__":
    result = evaluate(Path(sys.argv[1]))
    destination = Path(sys.argv[2])
    (destination / "report.json").write_text(json.dumps(result, indent=2) + "\n")
    (destination / "reward.txt").write_text(str(result["reward"]) + "\n")
