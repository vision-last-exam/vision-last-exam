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
    if type(answer) is not dict or set(answer) != {"slots", "offsets"}:
        raise ValueError
    offsets = answer["offsets"]
    if (
        type(offsets) is not list
        or len(offsets) != 40
        or not all(type(i) is int and i in range(-192, 193, 16) for i in offsets)
    ):
        raise ValueError
    z = answer["slots"]
    if type(z) is not list or len(z) != 20:
        raise ValueError
    for row in z:
        if (
            type(row) is not list
            or len(row) != 3
            or not all(type(i) is int for i in row)
            or row.count(0) != 1
        ):
            raise ValueError
    if sorted(sum(z, [])) != [0] * 20 + list(range(1, 41)):
        raise ValueError
    hit = sum(x == y and x != 0 for a, b in zip(z, gt["slots"]) for x, y in zip(a, b))
    return dict(
        reward=int(answer == gt),
        correct_packets=hit,
        correct_offsets=sum(u == v for u, v in zip(offsets, gt["offsets"])),
        total_packets=40,
        correct_rows=sum(x == y for x, y in zip(z, gt["slots"])),
        total_rows=20,
        missing_filters=sum(x.index(0) == y.index(0) for x, y in zip(z, gt["slots"])),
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
