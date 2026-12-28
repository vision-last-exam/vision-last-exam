"""Exact, typed comparison against the independent exposure log."""

import json
import os
from pathlib import Path


def reject(_):
    raise ValueError("Not a JSON integer")


def unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("Duplicate key")
    return result


def evaluate(path):
    truth = json.loads(Path(__file__).with_name("gt.json").read_text())
    try:
        if not path.is_file():
            return False
        answer = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique,
                            parse_float=reject, parse_constant=reject)
        if type(answer) is not dict or not answer or answer.keys() != truth.keys():
            return False
        for row in answer.values():
            if type(row) is not list or len(row) != 3:
                return False
            if not all(type(x) is int and 1 <= x <= 20 for x in row):
                return False
        return answer == truth
    except (OSError, ValueError, RecursionError, OverflowError):
        return False


if __name__ == "__main__":
    work = Path(os.environ.get("VLE_WORKSPACE_DIR", "/workspace"))
    logs = Path(os.environ.get("VLE_LOG_DIR", "/logs/verifier"))
    logs.mkdir(exist_ok=True, parents=True)
    reward = int(evaluate(work / "answer.json"))
    (logs / "reward.txt").write_text(f"{reward}\n")
    (logs / "report.json").write_text(json.dumps({"reward": reward}) + "\n")
