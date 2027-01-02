import json
import sys
from pathlib import Path


def reject(*_):
    raise ValueError


def unique(pairs):
    obj = dict(pairs)
    if len(pairs) != len(obj):
        reject()
    return obj


def assess(path):
    gt = json.loads(Path(__file__).with_name("gt.json").read_text())
    try:
        got = json.loads(Path(path).read_text(encoding="utf-8"),
                         object_pairs_hook=unique,
                         parse_float=reject, parse_constant=reject)
        valid = (type(got) is dict and got.keys() == gt.keys() and
                 all(type(v) is int and v > 0 for v in got.values()))
    except (ValueError, OSError, RecursionError, OverflowError):
        valid = False
    misses = [key for key in gt if not valid or got[key] != gt[key]]
    offsets = {k: got[k] - gt[k] for k in misses} if valid else {}
    return dict(reward=int(not misses), valid=valid, total=len(gt),
                correct=len(gt)-len(misses), errors=misses, signed_car_errors=offsets)


if __name__ == "__main__":
    answer, reward, report = sys.argv[1:]
    result = assess(answer)
    Path(report).write_text(json.dumps(result) + "\n")
    Path(reward).write_text(str(result["reward"]) + "\n")
