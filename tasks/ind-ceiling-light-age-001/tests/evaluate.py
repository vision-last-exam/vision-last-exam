"""Score a single whole-year estimate, without coercion or rounding."""

import json
import os
from pathlib import Path


def reject_constant(_):
    raise ValueError("Non-JSON number")


def single_field(pairs):
    if len(pairs) != 1 or pairs[0][0] != "years":
        raise ValueError("Expected one years field")
    return dict(pairs)


def score(raw, expected):
    if len(raw) > 4096:
        return 0
    try:
        data = json.loads(
            raw.decode("utf-8"),
            object_pairs_hook=single_field,
            parse_constant=reject_constant,
        )
    except (ValueError, OverflowError, RecursionError):
        return 0
    if not isinstance(data, dict):
        return 0
    years = data["years"]
    return int(type(years) is int and years >= 0 and years == expected)


def main():
    answer = Path(os.environ.get("VLE_WORKSPACE_DIR", "/workspace")) / "answer.json"
    logs = Path(os.environ.get("VLE_LOG_DIR", "/logs/verifier"))
    logs.mkdir(parents=True, exist_ok=True)
    truth = json.loads(Path(__file__).with_name("gt.json").read_text(encoding="utf-8"))
    reward = 0
    try:
        if not answer.is_symlink() and answer.is_file():
            with answer.open("rb") as stream:
                reward = score(stream.read(4097), truth["years"])
    except OSError:
        pass
    (logs / "reward.txt").write_text(f"{reward}\n", encoding="utf-8")
    (logs / "report.json").write_text(json.dumps({"reward": reward}) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
