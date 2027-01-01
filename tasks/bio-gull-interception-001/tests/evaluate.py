import json
import sys
from pathlib import Path


def unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate field")
    return result


def judge(path):
    gt = json.loads(Path(__file__).with_name("gt.json").read_text())
    try:
        obj = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique)
    except (OSError, ValueError, RecursionError):
        return 0
    if type(obj) is not dict or obj.keys() != gt.keys():
        return 0
    if type(obj["count"]) is not int or obj["count"] != gt["count"] or obj["outcomes"] != gt["outcomes"]:
        return 0
    if type(obj["contacts"]) is not list or len(obj["contacts"]) != len(gt["contacts"]):
        return 0
    for pred, ref in zip(obj["contacts"],gt["contacts"]):
        if ref is None:
            if pred is not None:
                return 0
            continue
        if type(pred) is not list or len(pred) != 3 or any(type(v) is not int for v in pred):
            return 0
        t,x,y = pred
        if not (0 <= t < 495 and 0 <= x < 720 and 0 <= y < 1280):
            return 0
        if abs(t-ref[0]) > 2 or (x-ref[1])**2 + (y-ref[2])**2 > 1600:
            return 0
    return 1


if __name__ == "__main__":
    logs = Path(sys.argv[2])
    logs.mkdir(parents=True, exist_ok=True)
    score = judge(Path(sys.argv[1]))
    (logs / "report.json").write_text(json.dumps({"reward": score}))
    (logs / "reward.txt").write_text(f"{score}\n")
