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
    if type(answer) is not dict or set(answer) != {"gain", "sites"}:
        raise ValueError
    if type(answer["gain"]) is not int or type(answer["sites"]) is not list:
        raise ValueError
    coords = set()
    for x in answer["sites"]:
        if (
            type(x) is not list
            or len(x) != 2
            or not all(type(i) is int and 1 <= i <= 190 for i in x)
            or tuple(x) in coords
        ):
            raise ValueError
        coords.add(tuple(x))
    site = coords == set(map(tuple, gt["sites"]))
    gain = answer["gain"] == gt["gain"]
    return {"reward": int(site and gain), "sites_correct": site, "gain_correct": gain}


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
