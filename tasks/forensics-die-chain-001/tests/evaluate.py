"""Grade only the two reported specimen IDs."""

import json
import os
from pathlib import Path


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key.strip() != key or key in result:
            raise ValueError("ambiguous key")
        result[key] = value
    return result


def reject(token):
    raise ValueError("invalid number")


def score(path):
    try:
        if not path.is_file() or path.stat().st_size > 4096:
            return 0
        answer = json.loads(
            path.read_bytes().decode("utf-8"),
            object_pairs_hook=unique,
            parse_constant=reject,
        )
        expected = json.loads(
            Path(__file__).with_name("expected.json").read_text("utf8")
        )
        return int(type(answer) is dict and answer == expected)
    except (OSError, ValueError, RecursionError, OverflowError, MemoryError):
        return 0


if __name__ == "__main__":
    root = Path(os.environ.get("VLE_WORKSPACE_DIR", "/workspace"))
    logs = Path(os.environ.get("VLE_LOG_DIR", "/logs/verifier"))
    logs.mkdir(parents=True, exist_ok=True)
    reward = score(root / "answer.json")
    (logs / "report.json").write_text(json.dumps({"reward": reward}) + "\n")
    (logs / "reward.txt").write_text(str(reward) + "\n")
    print(f"reward = {reward}")
