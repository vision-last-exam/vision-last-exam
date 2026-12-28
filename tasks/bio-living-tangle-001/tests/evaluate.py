"""Offline, exact comparison of disjoint unordered pairs and singletons."""

import argparse
import json
import os
from pathlib import Path
import stat


class InvalidAnswer(ValueError):
    """Messages are fixed strings, never supplied IDs or reference values."""


def unique_object(items):
    obj = {}
    for key, value in items:
        if key in obj:
            raise InvalidAnswer("Duplicate JSON key.")
        obj[key] = value
    return obj


def reject_number(_):
    raise InvalidAnswer("Numeric values are not allowed.")


def open_input(path, flags):
    flags |= getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    return os.open(path, flags)


def partition(record):
    if not isinstance(record, dict) or set(record) != {"pairs", "singles"}:
        raise InvalidAnswer("Each clip must contain only pairs and singles.")
    pairs, singles = record["pairs"], record["singles"]
    if not isinstance(pairs, list) or not isinstance(singles, list):
        raise InvalidAnswer("Both fields must be arrays.")
    if any(not isinstance(pair, list) or len(pair) != 2 for pair in pairs):
        raise InvalidAnswer("Each pair must be an array of two IDs.")
    points = singles + [point for pair in pairs for point in pair]
    if not points or any(not isinstance(p, str) or not p or p.strip() != p for p in points):
        raise InvalidAnswer("Expected nonempty, exact string IDs.")
    # Check multiplicity before set conversion, including reversed duplicates,
    # self-pairs, and IDs reused as both a singleton and a pair member.
    ids = set(points)
    if len(ids) != len(points):
        raise InvalidAnswer("A point ID was used more than once within a clip.")
    return ids, {tuple(sorted(pair)) for pair in pairs}, set(singles)


def load(path):
    if not stat.S_ISREG(path.lstat().st_mode):
        raise InvalidAnswer("Expected a regular file.")
    with open(path, "rb", opener=open_input) as file:
        if not stat.S_ISREG(os.fstat(file.fileno()).st_mode):
            raise InvalidAnswer("Expected a regular file.")
        raw = file.read()
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        raise InvalidAnswer("Invalid UTF-8 JSON.") from None
    data = json.loads(
        text,
        object_pairs_hook=unique_object,
        parse_int=reject_number,
        parse_float=reject_number,
        parse_constant=reject_number,
    )
    if not isinstance(data, dict) or not data:
        raise InvalidAnswer("Expected a nonempty object keyed by clip ID.")
    return {key: partition(value) for key, value in data.items()}


def grade(reference, answer):
    if reference.keys() != answer.keys():
        raise InvalidAnswer("Use the exact set of clip IDs.")
    pair_hits = single_hits = clip_hits = 0
    for clip, (ids, pairs, singles) in reference.items():
        given_ids, given_pairs, given_singles = answer[clip]
        if given_ids != ids:
            raise InvalidAnswer("Use the exact set of point IDs in each clip.")
        pair_hits += len(given_pairs & pairs)
        single_hits += len(given_singles & singles)
        clip_hits += given_pairs == pairs and given_singles == singles
    return {
        "reward": int(clip_hits == len(reference)),
        "valid_format": True,
        "correct_pairs": pair_hits,
        "correct_singles": single_hits,
        "correct_clips": clip_hits,
    }


def evaluate(gt_path, pred_path):
    # A damaged reference is a verifier setup error, not an agent failure.
    reference = load(gt_path)
    try:
        return grade(reference, load(pred_path))
    except InvalidAnswer as exc:
        reason = str(exc)
    except OSError:
        reason = "Missing or unreadable answer."
    except (ValueError, RecursionError):
        reason = "Invalid UTF-8 JSON."
    return {"reward": 0, "valid_format": False, "error": reason}


def main():
    parser = argparse.ArgumentParser()
    for name in ("gt", "pred", "reward", "report"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    report = evaluate(args.gt, args.pred)
    args.report.write_bytes((json.dumps(report, indent=2) + "\n").encode("utf-8"))
    args.reward.write_bytes((str(report["reward"]) + "\n").encode("ascii"))
    print(json.dumps(report))


if __name__ == "__main__":
    main()
