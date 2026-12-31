"""Offline exact-set verifier."""
import json
import os
import re
from pathlib import Path


def reject(*args):
    raise ValueError("invalid JSON value")


def no_repeats(pairs):
    result = dict(pairs)
    if len(pairs) != len(result):
        reject()
    return result


def parse(path):
    obj = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=no_repeats,
                     parse_constant=reject, parse_float=reject, parse_int=reject)
    if type(obj) is not dict or set(obj) != {"keys"}:
        reject()
    keys = obj["keys"]
    if type(keys) is not list or any(
        type(k) is not str or not re.fullmatch("[1-8][1-5]", k) for k in keys
    ):
        reject()
    if len(set(keys)) != len(keys):
        reject()
    return set(keys)


if __name__ == "__main__":
    answer = Path(os.environ.get("VLE_WORKSPACE_DIR", "/workspace")) / "answer.json"
    log = Path(os.environ.get("VLE_LOG_DIR", "/logs/verifier"))
    log.mkdir(exist_ok=True, parents=True)
    target = parse(Path(__file__).with_name("gt.json"))
    try:
        pred = parse(answer)
        report = {"valid": True, "matched": len(pred & target),
                  "missing": len(target - pred), "extra": len(pred - target),
                  "reward": int(pred == target)}
    except (OSError, ValueError, TypeError, OverflowError, RecursionError):
        report = {"valid": False, "reward": 0}
    (log / "report.json").write_text(json.dumps(report) + "\n")
    (log / "reward.txt").write_text(str(report["reward"]) + "\n")
