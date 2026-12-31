"""Offline binary verifier."""
import json
import sys
from pathlib import Path


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate key")
    return obj


def grade(path):
    ref = json.loads(Path(__file__).with_name("gt.json").read_text())["side"]
    invalid = dict(reward=0, correct=0, valid=False)
    if path.is_symlink() or not path.is_file():
        return invalid
    try:
        with path.open("rb") as file:
            raw = file.read(65537)
        if len(raw) > 65536:
            return invalid
        obj = json.loads(raw.decode("utf-8"), object_pairs_hook=unique)
    except (OSError, ValueError, RecursionError):
        return invalid
    if type(obj) is not dict or set(obj) != {"side"}:
        return invalid
    keys = obj["side"]
    if type(keys) is not list or len(keys) != len(ref):
        return invalid
    if any(type(v) is not str for v in keys) or sorted(keys) != sorted(ref):
        return invalid
    hits = [a == b for a, b in zip(keys, ref)]
    return dict(valid=True, reward=int(all(hits)), correct=sum(hits), total=len(ref))


if __name__ == "__main__":
    log = Path(sys.argv[2])
    log.mkdir(parents=True, exist_ok=True)
    report = grade(Path(sys.argv[1]))
    (log / "report.json").write_text(json.dumps(report) + "\n")
    (log / "reward.txt").write_text(str(report["reward"]) + "\n")
