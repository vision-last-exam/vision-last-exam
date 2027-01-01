"""Grade one reconstructed observation log, preserving JSON types and array order."""

import argparse
import json
import os
from pathlib import Path

LIMIT = 65536


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate key")
    return obj


def reject(token):
    raise ValueError("expected integer JSON numbers")


def open_regular(path, flags):
    return os.open(
        path, flags | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    )


def read(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError("expected a regular file")
    with open(path, "rb", opener=open_regular) as f:
        data = f.read(LIMIT + 1)
    if len(data) > LIMIT:
        raise ValueError("oversized file")
    return json.loads(
        data.decode("utf-8-sig"),
        object_pairs_hook=unique,
        parse_float=reject,
        parse_constant=reject,
    )


def equal(value, expected):
    # Python otherwise treats a boolean as the corresponding integer zero or one.
    if type(value) is not type(expected):
        return False
    if isinstance(expected, list):
        return len(value) == len(expected) and all(
            equal(a, b) for a, b in zip(value, expected)
        )
    return value == expected


def grade(path, gt):
    try:
        obj = read(path)
    except (OSError, ValueError, RecursionError, OverflowError):
        return {"reward": 0, "invalid": True}
    if not isinstance(obj, dict) or obj.keys() != gt.keys():
        return {"reward": 0, "invalid": True}
    fields = {k: equal(obj[k], v) for k, v in gt.items()}
    return {"reward": int(all(fields.values())), "fields": fields}


def main():
    parser = argparse.ArgumentParser()
    for name in ("pred", "gt", "reward", "report"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    result = grade(args.pred, read(args.gt))
    args.reward.parent.mkdir(parents=True, exist_ok=True)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(result) + "\n", encoding="utf-8")
    args.reward.write_text(str(result["reward"]) + "\n", encoding="ascii")


if __name__ == "__main__":
    main()
