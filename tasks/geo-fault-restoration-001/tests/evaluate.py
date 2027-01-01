"""Binary verifier. Only the two integer residuals enter the distance test."""
import json
import os
from pathlib import Path


def invalid(_):
    raise ValueError("Invalid constant")


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result or key.strip() != key:
            raise ValueError("Invalid key")
        result[key] = value
    return result


def score(answer, truth):
    if type(answer) is not dict or answer.keys() != truth.keys():
        return 0
    if answer["slip_sense"] != truth["slip_sense"]:
        return 0
    p = answer["downstream_channel_xy"]
    if type(p) is not list or len(p) != 2:
        return 0
    if any(type(i) is not int or not 0 <= i <= 2047 for i in p):
        return 0
    return int(sum((i - j)**2 for i, j in zip(p, truth["downstream_channel_xy"])) <= 324)


def main():
    workspace = Path(os.environ.get("VLE_WORKSPACE_DIR", "/workspace"))
    logs = Path(os.environ.get("VLE_LOG_DIR", "/logs/verifier"))
    logs.mkdir(parents=True, exist_ok=True)
    truth = json.loads(Path(__file__).with_name("expected.json").read_text(encoding="utf-8"))
    reward = 0
    try:
        file = workspace / "answer.json"
        if file.is_file() and not file.is_symlink():
            answer = json.loads(file.read_text(encoding="utf-8"),
                                object_pairs_hook=unique, parse_constant=invalid)
            reward = score(answer, truth)
    except (ValueError, OSError, OverflowError, RecursionError, TypeError):
        pass
    report = json.dumps({"reward": reward})
    (logs / "report.json").write_text(report + "\n", encoding="utf-8")
    (logs / "reward.txt").write_text(str(reward) + "\n", encoding="ascii")
    print(report)


if __name__ == "__main__":
    main()
