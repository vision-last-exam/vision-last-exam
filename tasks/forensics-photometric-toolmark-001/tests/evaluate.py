"""Offline, exact-match verifier for anonymous barrel assignments."""
import argparse
import json
from pathlib import Path


def unique_object(items):
    result = dict(items)
    if len(items) != len(result):
        raise ValueError("duplicate key")
    return result


def evaluate(path, truth):
    try:
        if not path.is_file():
            raise ValueError("missing prediction")
        obj = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_object)
        if not isinstance(obj, dict) or set(obj) != {"assignments"}:
            raise ValueError("wrong top-level schema")
        labels = obj["assignments"]
        if not isinstance(labels, dict) or labels.keys() != truth.keys():
            raise ValueError("wrong scan keys")
        if any(type(x) is not str or x not in {*"ABCDEFGH", "OUT"} for x in labels.values()):
            raise ValueError("invalid source")
    except (OSError, ValueError, RecursionError):
        return {"pass": False, "reward": 0, "error": "Missing or invalid answer"}
    correct = sum(labels[key] == value for key, value in truth.items())
    passed = correct == len(truth)
    return {"pass": passed, "reward": int(passed), "correct": correct, "total": len(truth)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for name in ("gt", "pred", "report", "reward"):
        parser.add_argument("--" + name, required=True, type=Path)
    args = parser.parse_args()
    truth = json.loads(args.gt.read_text(encoding="utf-8"))["assignments"]
    report = evaluate(args.pred, truth)
    for dest in (args.report, args.reward):
        dest.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report) + "\n", encoding="utf-8")
    args.reward.write_text(str(report["reward"]) + "\n", encoding="utf-8")
    print(json.dumps(report))
