"""Exact undercount and chronological placements, independent of array order."""
import json
import sys
from pathlib import Path


def reject(_):
    raise ValueError("invalid number")


def unique(pairs):
    if len(dict(pairs)) != len(pairs):
        raise ValueError("duplicate key")
    return dict(pairs)


def load(path):
    try:
        if not path.is_file():
            return None
        data = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique,
                          parse_float=reject, parse_constant=reject)
        if type(data) is not dict:
            return None
        if set(data) != {"length_mm", "placements"}:
            return None
        length, seq = data["length_mm"], data["placements"]
        if type(length) is not int or length < 1 or type(seq) is not list:
            return None
        if any(type(i) is not int or i < 1 for i in seq) or len(set(seq)) != len(seq):
            return None
        return {"length_mm": length, "placements": sorted(seq)}
    except (OSError, ValueError, TypeError, OverflowError, RecursionError):
        return None


def truth():
    return json.loads(Path(__file__).with_name("gt.json").read_text())


if __name__ == "__main__":
    workspace, log = map(Path, sys.argv[1:])
    log.mkdir(exist_ok=True, parents=True)
    answer = load(workspace / "answer.json")
    score = int(answer == truth())
    (log / "report.json").write_text(json.dumps({"reward": score}))
    (log / "reward.txt").write_text(f"{score}\n")
