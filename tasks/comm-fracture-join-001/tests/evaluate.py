import json
import os
import stat
import sys
from pathlib import Path

def unique(pairs):
    out = {}
    for k, v in pairs:
        if k in out or k != k.strip():
            raise ValueError("invalid key")
        out[k] = v
    return out

def reject(value):
    raise ValueError("invalid number")

def read(path):
    s = path.lstat()
    if not stat.S_ISREG(s.st_mode) or s.st_size > 4096:
        raise ValueError("invalid file")
    return json.loads(path.read_bytes().decode("utf-8"), object_pairs_hook=unique,
                      parse_float=reject, parse_constant=reject)

def grade(value, ref):
    schema = type(value) is dict and value.keys() == ref.keys()
    hit = {k: bool(schema and type(value[k]) is type(v) and value[k] == v)
           for k, v in ref.items()}
    return dict(reward=int(schema and all(hit.values())), exact_keys=schema,
                matches=hit, fraction=sum(hit.values()) / len(hit))

if __name__ == "__main__":
    ref = read(Path(__file__).with_name("gt.json"))
    base = Path(os.environ.get("VLE_WORKSPACE_DIR", "/workspace"))
    log = Path(os.environ.get("VLE_LOG_DIR", "/logs/verifier"))
    log.mkdir(parents=True, exist_ok=True)
    try:
        value = read(base / "answer.json")
    except (OSError, ValueError, RecursionError, OverflowError):
        value = None
    result = grade(value, ref)
    (log / "report.json").write_text(json.dumps(result) + "\n")
    (log / "reward.txt").write_text(str(result["reward"]) + "\n")
