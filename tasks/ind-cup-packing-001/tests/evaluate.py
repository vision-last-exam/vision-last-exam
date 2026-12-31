import json
import sys
from pathlib import Path


def object_once(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate key")
    return obj


def bad_number(_):
    raise ValueError("number not allowed")


def read_answer(path):
    try:
        obj = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=object_once,
                         parse_float=bad_number, parse_int=bad_number, parse_constant=bad_number)
        if type(obj) is not dict or set(obj) != {"order"} or type(obj["order"]) is not str:
            return None
        seq = obj["order"].strip()
        return seq.upper() if seq.isascii() and seq.isalpha() else None
    except (OSError, ValueError, RecursionError, OverflowError, MemoryError):
        return None


if __name__ == "__main__":
    work, logs = map(Path, sys.argv[1:])
    logs.mkdir(parents=True, exist_ok=True)
    truth = json.loads(Path(__file__).with_name("gt.json").read_text())["order"]
    got = read_answer(work / "answer.json")
    reward = int(got == truth)
    (logs / "reward.txt").write_text(f"{reward}\n")
    (logs / "report.json").write_text(json.dumps({"reward": reward}) + "\n")
