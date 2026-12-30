"""Offline binary grader. Keep malformed predictions on the normal zero-reward path."""

import json
import sys
from pathlib import Path


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result or key != key.strip():
            raise ValueError("noncanonical key")
        result[key] = value
    return result


def reject(_):
    raise ValueError("nonstandard constant")


def grade(answer, gt):
    if type(answer) is not dict or set(answer) != {"histories", "matching", "keys"}:
        raise ValueError
    if (
        type(answer["histories"]) is not int
        or type(answer["matching"]) is not int
        or type(answer["keys"]) is not list
    ):
        raise ValueError
    sets = set()
    for row in answer["keys"]:
        if type(row) is not list or not all(
            type(i) is int and 1 <= i <= 256 for i in row
        ):
            raise ValueError
        key = tuple(sorted(row))
        if len(set(key)) != len(key) or key in sets:
            raise ValueError
        sets.add(key)
    matches = [answer[k] == gt[k] for k in ("histories", "matching")] + [
        sets == {tuple(sorted(r)) for r in gt["keys"]}
    ]
    return dict(
        reward=int(all(matches)),
        histories_correct=matches[0],
        matching_correct=matches[1],
        keys_correct=matches[2],
    )


def main(ws, log):
    gt = json.loads(Path(__file__).with_name("gt.json").read_text(encoding="utf-8"))
    report = {"reward": 0, "status": "invalid or missing answer"}
    try:
        prediction = ws / "answer.json"
        if (
            prediction.is_file()
            and not prediction.is_symlink()
            and prediction.stat().st_size <= 65536
        ):
            answer = json.loads(
                prediction.read_text(encoding="utf-8"),
                object_pairs_hook=unique,
                parse_constant=reject,
            )
            report = grade(answer, gt)
    except (
        ValueError,
        OSError,
        TypeError,
        OverflowError,
        RecursionError,
        IndexError,
        KeyError,
    ):
        pass
    log.mkdir(exist_ok=True, parents=True)
    (log / "report.json").write_text(
        json.dumps(report, sort_keys=True) + "\n", encoding="utf-8"
    )
    (log / "reward.txt").write_text(str(report["reward"]) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
