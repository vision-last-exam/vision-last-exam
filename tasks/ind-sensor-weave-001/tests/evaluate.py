"""Exact lane-map comparison, with no numeric coercion."""
from pathlib import Path
import sys
import json


def object_fields(pairs):
    result = dict(pairs)
    if len(result) != len(pairs) or any(k != k.strip() for k in result):
        raise ValueError("duplicate or padded key")
    return result


def grade(path):
    gt = json.loads(Path(__file__).with_name("gt.json").read_text())
    try:
        if not path.is_file() or path.is_symlink():
            return 0
        answer = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=object_fields)
        if type(answer) is not dict or answer.keys() != gt.keys():
            return 0
        for label, row in answer.items():
            if type(row) is not list or len(row) != 7 or any(type(x) is not int for x in row):
                return 0
            if row != gt[label]:
                return 0
        return 1
    except (OSError, ValueError, RecursionError, OverflowError):
        return 0


if __name__ == "__main__":
    path, reward, report = map(Path, sys.argv[1:])
    result = grade(path)
    reward.write_text(f"{result}\n")
    report.write_text(json.dumps({"reward": result})+"\n")
