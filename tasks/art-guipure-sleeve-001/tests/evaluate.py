"""Binary multiset comparison. Malformed submissions fail closed."""
import json
import os
from pathlib import Path


def reject(*args):
    raise ValueError("Invalid JSON value")


def unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        reject()
    return result


def read_answer(path):
    a = json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=unique,
                   parse_constant=reject, parse_float=reject)
    if type(a) is not dict or set(a) != {"open", "closed"}:
        reject()
    for v in a.values():
        if type(v) is not list or any(type(x) is not int or x < 1 for x in v):
            reject()
    return {k: sorted(v) for k, v in a.items()}


if __name__ == "__main__":
    out = Path(os.environ.get("VLE_LOG_DIR", "/logs/verifier"))
    out.mkdir(parents=True, exist_ok=True)
    reward = 0
    reason = "Invalid or missing answer"
    try:
        gt = read_answer(Path(__file__).with_name("gt.json"))
        answer = read_answer(Path(os.environ.get("VLE_WORKSPACE_DIR", "/workspace")) / "answer.json")
        reward = int(answer == gt)
        reason = "Correct" if reward else "Route multisets differ"
    except Exception:
        pass
    (out / "reward.txt").write_text(str(reward) + "\n")
    (out / "report.json").write_text(json.dumps({"reward": reward, "reason": reason}) + "\n")
