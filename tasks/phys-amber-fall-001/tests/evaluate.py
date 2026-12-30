import json
from pathlib import Path
import sys


def reject(*args):
    raise ValueError("invalid value")


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        reject()
    return obj


def parse(path):
    try:
        doc = json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=unique,
                         parse_constant=reject, parse_float=reject)
        if type(doc) is not dict or set(doc) != {"inlets"}:
            return None
        values = doc["inlets"]
        if type(values) is not list or len(values) != 5:
            return None
        if not all(type(x) is int and 1 <= x <= 36 for x in values):
            return None
        return set(values) if len(set(values)) == 5 else None
    except (OSError, ValueError, TypeError, RecursionError, OverflowError):
        return None


if __name__ == "__main__":
    truth = parse(Path(__file__).with_name("gt.json"))
    candidate = parse(sys.argv[1])
    reward = int(candidate is not None and candidate == truth)
    Path(sys.argv[2]).write_text(str(reward) + "\n")
    Path(sys.argv[3]).write_text(json.dumps({"reward": reward, "valid": candidate is not None}) + "\n")
