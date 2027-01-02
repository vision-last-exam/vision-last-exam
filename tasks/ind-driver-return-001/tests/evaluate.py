import json
import os
from pathlib import Path


def unique(pairs):
    result = dict(pairs)
    if len(pairs) != len(result):
        raise ValueError("duplicate")
    return result


def reject(value):
    raise ValueError("number")


def read(path):
    try:
        obj = json.loads(path.read_text("utf-8"), object_pairs_hook=unique,
                         parse_float=reject, parse_int=reject, parse_constant=reject)
        if type(obj) is dict and set(obj) == {"holes"}:
            seq = obj["holes"]
            if isinstance(seq, list) and all(type(h) is str and len(h) == 1
                                             and h in "ABCDEFGH" for h in seq):
                return seq
    except (ValueError, OSError, RecursionError, OverflowError, MemoryError):
        pass
    return None


if __name__ == "__main__":
    ws = Path(os.getenv("VLE_WORKSPACE_DIR", "/workspace"))
    log = Path(os.getenv("VLE_LOG_DIR", "/logs/verifier"))
    log.mkdir(parents=True, exist_ok=True)
    truth = json.loads(Path(__file__).with_name("gt.json").read_text())["holes"]
    reward = int(read(ws / "answer.json") == truth)
    (log / "reward.txt").write_text(f"{reward}\n")
    (log / "report.json").write_text(json.dumps({"reward": reward}) + "\n")
