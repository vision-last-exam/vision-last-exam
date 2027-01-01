"""Exact recovery of each source quotation's manuscript coordinates."""
import json
from pathlib import Path
import sys


def unique(pairs):
    d = dict(pairs)
    if len(d) != len(pairs):
        raise ValueError("duplicate key")
    return d


def score(path):
    gt = json.loads(Path(__file__).with_name("gt.json").read_text())
    invalid = {"reward": 0, "schema_valid": False, "correct": 0, "total": 24}
    try:
        pred = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique)
        if type(pred) is not dict or pred.keys() != gt.keys():
            return invalid
        for row in pred.values():
            if type(row) is not list or len(row) != 3:
                return invalid
            if any(type(x) is not int for x in row):
                return invalid
            p, c, k = row
            if not (1 <= p <= 8 and 1 <= c <= 9 and 3 <= k <= 7):
                return invalid
    except (OSError, ValueError, RecursionError, OverflowError):
        return invalid
    correct = sum(pred[key] == row for key,row in gt.items())
    return {"reward": int(correct == 24), "schema_valid": True,
            "correct": correct, "total": 24,
            "page_matches": sum(pred[k][0] == r[0] for k,r in gt.items()),
            "page_column_matches": sum(pred[k][:2] == r[:2] for k,r in gt.items()),
            "split_matches": sum(pred[k][2] == r[2] for k,r in gt.items())}


if __name__ == "__main__":
    result = score(Path(sys.argv[1]))
    logs = Path(sys.argv[2])
    logs.mkdir(parents=True, exist_ok=True)
    (logs / "report.json").write_text(json.dumps(result,indent=2) + "\n")
    (logs / "reward.txt").write_text(str(result["reward"]) + "\n")
    print(json.dumps(result))
