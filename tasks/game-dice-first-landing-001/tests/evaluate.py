import json
import os
from pathlib import Path


def reject(*args):
    raise ValueError("invalid number")


def unique(pairs):
    d = dict(pairs)
    if len(d) != len(pairs):
        raise ValueError("duplicate")
    return d


def read_answer(path):
    try:
        data = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique,
                          parse_float=reject, parse_constant=reject)
        if type(data) is dict and set(data) == {"clacks"}:
            xs = data["clacks"]
            if type(xs) is list and len(xs) == 6 and all(
                    type(x) is int and 0 <= x <= 6 for x in xs):
                return xs
    except (ValueError, OSError, OverflowError, RecursionError, MemoryError):
        pass
    return None


if __name__ == "__main__":
    log = Path(os.environ.get("VLE_LOG_DIR", "/logs/verifier"))
    log.mkdir(parents=True, exist_ok=True)
    got = read_answer(Path(os.environ.get("VLE_WORKSPACE_DIR", "/workspace")) / "answer.json")
    goal = json.loads(Path(__file__).with_name("gt.json").read_text())["clacks"]
    reward = int(got == goal)
    (log / "reward.txt").write_text(str(reward) + "\n")
    (log / "report.json").write_text(json.dumps({"reward": reward, "valid": got is not None}) + "\n")
