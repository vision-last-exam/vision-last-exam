"""Grade one ordered crossing-pair code, offline."""
import json
from pathlib import Path
import stat
import sys


def unique(pairs):
    obj = dict(pairs)
    if len(pairs) != len(obj):
        raise ValueError("Duplicate key")
    return obj


def parse(path):
    if not stat.S_ISREG(path.lstat().st_mode):
        raise ValueError("Expected a regular file")
    with path.open("rb") as stream:
        raw = stream.read(4097)
    if len(raw) > 4096:
        raise ValueError("Oversize answer")
    obj = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique)
    if type(obj) is not dict or set(obj) != {"partners"}:
        raise ValueError("Wrong fields")
    pairs = obj["partners"]
    if (
        type(pairs) is not list
        or len(pairs) != 36
        or any(type(n) is not int for n in pairs)
        or sorted(pairs) != list(range(2, 73, 2))
    ):
        raise ValueError("Expected a permutation of the even visits")
    return pairs


def evaluate(path):
    gt = json.loads(Path(__file__).with_name("gt.json").read_text())["partners"]
    try:
        pairs = parse(path)
    except (OSError, ValueError, RecursionError):
        return {"valid_format": False, "reward": 0}
    return {
        "valid_format": True,
        "correct_pairs": sum(a == b for a, b in zip(gt, pairs)),
        "reward": int(pairs == gt),
    }


if __name__ == "__main__":
    report = evaluate(Path(sys.argv[1]))
    logs = Path(sys.argv[2])
    (logs / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    (logs / "reward.txt").write_text(str(report["reward"]) + "\n")
