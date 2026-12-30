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
    if type(answer) is not dict or set(answer) != {"flight", "volumes"}:
        raise ValueError
    if type(answer["flight"]) is not int or answer["flight"] not in range(1, 175):
        raise ValueError
    table = answer["volumes"]
    if (
        type(table) is not list
        or len(table) != 5
        or not all(type(row) is list and len(row) == 11 for row in table)
    ):
        raise ValueError
    if any(type(r) is not list or len(r) != 4 for row in table for r in row):
        raise ValueError
    ids = sum(sum(table, []), [])
    if not all(type(i) is int for i in ids) or sorted(ids) != list(range(1, 221)):
        raise ValueError
    by_volume = [
        sum(i == j for i, j in zip(sum(a, []), sum(b, [])))
        for a, b in zip(table, gt["volumes"])
    ]
    return dict(
        reward=int(answer == gt),
        flight_correct=answer["flight"] == gt["flight"],
        by_volume=by_volume,
        correct=sum(by_volume),
        total=220,
        complete_sweeps=sum(
            i == j for i, j in zip(sum(table, []), sum(gt["volumes"], []))
        ),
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
