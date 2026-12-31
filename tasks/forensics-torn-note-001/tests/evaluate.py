"""Strict whole-line grading, with edit distance only for diagnostics."""

import json
import os
from pathlib import Path
import stat
import sys
import unicodedata


def normalize(value):
    folded = unicodedata.normalize("NFKC", value).casefold()
    return "".join(
        c for c in folded if not c.isspace() and not unicodedata.category(c).startswith("P")
    )


def distance(pred, truth):
    last = list(range(len(truth) + 1))
    for i, x in enumerate(pred, 1):
        row = [i]
        for j, y in enumerate(truth, 1):
            row.append(min(row[-1] + 1, last[j] + 1, last[j - 1] + (x != y)))
        last = row
    return last[-1]


def reject(_):
    raise ValueError("unexpected number")


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate keys")
    return obj


def read_text(path):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as f:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise ValueError("regular file required")
        data = f.read(4097)
    if len(data) > 4096:
        raise ValueError("size")
    obj = json.loads(
        data.decode("utf-8-sig"),
        object_pairs_hook=unique,
        parse_constant=reject,
        parse_float=reject,
        parse_int=reject,
    )
    if type(obj) is not dict or set(obj) != {"text"} or type(obj["text"]) is not str:
        raise ValueError("schema")
    obj["text"].encode("utf-8")
    return normalize(obj["text"])


def evaluate(answer, gt):
    try:
        got = read_text(answer)
    except (OSError, ValueError, OverflowError, RecursionError) as exc:
        return dict(valid_format=False, reason=type(exc).__name__, reward=0)
    target = normalize(gt["text"])
    d = distance(got, target)
    return dict(
        valid_format=True,
        edit_distance=d,
        character_error_rate=d / len(target),
        reward=int(got == target),
    )


if __name__ == "__main__":
    pred, gt, reward, report = map(Path, sys.argv[1:])
    result = evaluate(pred, json.loads(gt.read_text(encoding="utf-8")))
    report.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    reward.write_text(str(result["reward"]) + "\n")
