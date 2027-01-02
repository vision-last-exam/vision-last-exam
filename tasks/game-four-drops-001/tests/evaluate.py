"""Score a single line, unordered, with no type coercions."""
import json
import sys
from pathlib import Path


def reject(*_):
    raise ValueError("invalid answer")


def unique(pairs):
    obj = dict(pairs)
    if len(pairs) != len(obj):
        reject()
    return obj


def score(path):
    expected = set(json.loads(Path(__file__).with_name("gt.json").read_text())["moves"])
    valid = False
    got = set()
    try:
        raw = Path(path).read_text(encoding="utf-8")
        obj = json.loads(raw, object_pairs_hook=unique, parse_constant=reject, parse_float=reject)
        if type(obj) is not dict or set(obj) != {"moves"}:
            reject()
        moves = obj["moves"]
        if type(moves) is not list or any(type(m) is not int or not 1 <= m <= 42 for m in moves):
            reject()
        if len(moves) != len(set(moves)):
            reject()
        got = set(moves)
        valid = True
    except (OSError, ValueError, RecursionError, OverflowError):
        pass
    return dict(reward=int(valid and got == expected), valid=valid,
                total=len(expected), correct=len(expected & got),
                missing=sorted(expected - got), extra=sorted(got - expected))


if __name__ == "__main__":
    report = score(sys.argv[1])
    Path(sys.argv[2]).write_text(str(report["reward"]) + "\n")
    Path(sys.argv[3]).write_text(json.dumps(report) + "\n")
