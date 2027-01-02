"""Grade one discrete allocation."""
import json
import os
from pathlib import Path


def invalid(*_):
    raise ValueError("Invalid answer")


def unique(items):
    obj = dict(items)
    if len(obj) != len(items):
        invalid()
    return obj


def read(path):
    try:
        answer = json.loads(path.read_text(encoding="utf-8"),
                            object_pairs_hook=unique, parse_constant=invalid,
                            parse_int=invalid, parse_float=invalid)
        if isinstance(answer, dict) and set(answer) == {"plates"}:
            s = answer["plates"]
            if isinstance(s, str) and len(s) == 6 and set(s) <= set("WSGU"):
                return s
    except (ValueError, OSError, RecursionError, OverflowError):
        pass
    return None


if __name__ == "__main__":
    root = Path(os.environ.get("VLE_WORKSPACE_DIR", "/workspace"))
    logs = Path(os.environ.get("VLE_LOG_DIR", "/logs/verifier"))
    logs.mkdir(exist_ok=True, parents=True)
    reference = json.loads(Path(__file__).with_name("gt.json").read_text())["plates"]
    score = int(read(root / "answer.json") == reference)
    (logs / "reward.txt").write_text(f"{score}\n")
    (logs / "report.json").write_text(json.dumps({"reward": score}) + "\n")
