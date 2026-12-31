"""Offline binary verifier for one fixed-offset timestamp."""

import argparse
from datetime import datetime
import json
from pathlib import Path
import re

FORMAT = "%m-%d %H:%M"
DATE_LIMIT = 10
CLOCK_LIMIT = 60


def unique_object(pairs):
    if len(dict(pairs)) != len(pairs):
        raise ValueError("duplicate key")
    return dict(pairs)


def reject_constant(value):
    raise ValueError(value)


def parse_stamp(text):
    if not isinstance(text, str) or not re.fullmatch(
        r"(?:[0-9]{4}-)?[0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2}", text
    ):
        raise ValueError("invalid timestamp")
    # Strip the optional year before validating. Use a common leap calendar
    # for both dates so a bare Feb 29 is valid and no year affects scoring.
    return datetime.strptime("2000-" + text[-11:], "%Y-" + FORMAT)


def parse_answer(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError("not a regular file")
    with path.open("rb") as stream:
        raw = stream.read(4097)
    if len(raw) > 4096:
        raise ValueError("oversize")
    doc = json.loads(
        raw.decode("utf-8"),
        object_pairs_hook=unique_object,
        parse_constant=reject_constant,
    )
    if not isinstance(doc, dict) or set(doc) != {"timestamp"}:
        raise ValueError("invalid schema")
    return parse_stamp(doc["timestamp"])


def evaluate(gt, path):
    try:
        pred = parse_answer(path)
        gt = gt.replace(year=2000)
    except (OSError, ValueError, RecursionError, OverflowError):
        return {"reward": 0, "valid": False}
    day_delta = (pred.date() - gt.date()).days
    clock_delta = 60 * (pred.hour - gt.hour) + pred.minute - gt.minute
    return {
        "valid": True,
        "timestamp": pred.strftime(FORMAT),
        "date_delta_days": day_delta,
        "time_delta_minutes": clock_delta,
        "reward": int(abs(day_delta) <= DATE_LIMIT and abs(clock_delta) <= CLOCK_LIMIT),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for key in ("gt", "pred", "report", "reward"):
        parser.add_argument("--" + key, type=Path, required=True)
    args = parser.parse_args()
    truth = json.loads(args.gt.read_text(encoding="utf-8"))["timestamp"]
    result = evaluate(parse_stamp(truth), args.pred)
    args.report.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    args.reward.write_text(str(result["reward"]) + "\n", encoding="ascii")
