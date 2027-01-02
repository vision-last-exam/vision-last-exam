import json
import sys
from pathlib import Path


def reject(_):
    raise ValueError("Invalid number")


def unique(pairs):
    if len(dict(pairs)) != len(pairs):
        raise ValueError("Duplicate key")
    return dict(pairs)


def parse(path):
    try:
        if not path.is_file():
            return None
        obj = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique,
                         parse_constant=reject, parse_float=reject)
        if type(obj) is not dict or set(obj) != {"pairs"}:
            return None
        pairs = obj["pairs"]
        if type(pairs) is not list or len(pairs) != 2:
            return None
        for p in pairs:
            if type(p) is not list or len(p) != 2:
                return None
            if any(type(i) is not int or not 0 <= i <= 15 for i in p) or p[0] == p[1]:
                return None
        return [sorted(p) for p in pairs]
    except (ValueError, OSError, RecursionError, OverflowError):
        return None


if __name__ == "__main__":
    workspace, logs = map(Path, sys.argv[1:])
    logs.mkdir(parents=True, exist_ok=True)
    target = parse(Path(__file__).with_name("gt.json"))
    submitted = parse(workspace / "answer.json")
    reward = int(submitted is not None and submitted == target)
    (logs / "reward.txt").write_text(str(reward) + "\n")
    (logs / "report.json").write_text(json.dumps({"reward": reward, "valid": submitted is not None}) + "\n")
