#!/usr/bin/env python3
"""Score landmark reprojection in integer pixel coordinates, offline."""

import argparse
import json
import os
import stat
from pathlib import Path

LIMIT = 262144


def reject(_):
    raise ValueError("invalid number")


def bounded_int(s):
    # Avoid converting arbitrary-precision integers at all.
    if len(s) > 3:
        raise ValueError("integer out of range")
    return int(s)


def unique(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError("duplicate key")
        obj[key] = value
    return obj


def read_answer(path):
    if not stat.S_ISREG(path.lstat().st_mode):
        raise ValueError("expected regular file")
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as f:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise ValueError("expected regular file")
        data = f.read(LIMIT + 1)
    if len(data) > LIMIT:
        raise ValueError("file too large")
    return json.loads(
        data.decode("utf-8"),
        parse_int=bounded_int,
        parse_float=reject,
        parse_constant=reject,
        object_pairs_hook=unique,
    )


def evaluate(path, truth):
    try:
        pred = read_answer(path)
    except FileNotFoundError:
        return {"reward": 0, "reason": "missing answer"}
    except (ValueError, OSError, OverflowError, RecursionError, TypeError):
        return {"reward": 0, "reason": "invalid file, encoding, JSON, key or number"}
    if type(pred) is not dict or set(pred) != {"frames"}:
        return {"reward": 0, "reason": "expected a single frames key"}
    rows = pred["frames"]
    labels = truth["frames"]
    if type(rows) is not list or len(rows) != len(labels):
        return {"reward": 0, "reason": "incorrect frame count"}
    correct = profiles = 0
    peak = 0
    worst_mean = 0
    failed = []
    for i, (row, target) in enumerate(zip(rows, labels)):
        if type(row) is not dict or set(row) != {"profile", "xy"}:
            return {"reward": 0, "reason": "wrong frame schema", "index": i}
        k, xy = row["profile"], row["xy"]
        if type(k) is not int or not 0 <= k <= 5:
            return {"reward": 0, "reason": "invalid profile", "index": i}
        if type(xy) is not list or len(xy) != (18 if k < 4 else 26):
            return {"reward": 0, "reason": "wrong landmark count", "index": i}
        for pt in xy:
            if (
                type(pt) is not list
                or len(pt) != 2
                or any(type(v) is not int for v in pt)
                or not (0 <= pt[0] < 592 and 0 <= pt[1] < 560)
            ):
                return {"reward": 0, "reason": "invalid pixel coordinate", "index": i}
        if k != target["profile"]:
            failed.append(i)
            continue
        profiles += 1
        sq = [(x - u) ** 2 + (y - v) ** 2 for (x, y), (u, v) in zip(xy, target["xy"])]
        peak = max(peak, max(sq))
        worst_mean = max(worst_mean, sum(sq) / len(sq))
        if max(sq) <= 64 and sum(sq) <= 16 * len(sq):
            correct += 1
        else:
            failed.append(i)
    return {
        "reward": int(correct == len(rows)),
        "correct": correct,
        "total": len(rows),
        "profiles_correct": profiles,
        "failed_indices": failed,
        "peak_squared_error_on_matched_profiles": peak if profiles else None,
        "worst_mse_on_matched_profiles": worst_mean if profiles else None,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for arg in ("gt", "pred", "reward", "report"):
        parser.add_argument("--" + arg, type=Path, required=True)
    args = parser.parse_args()
    report = evaluate(args.pred, json.loads(args.gt.read_text(encoding="utf-8")))
    for path in (args.report, args.reward):
        path.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    args.reward.write_text(str(report["reward"]) + "\n", encoding="ascii")
    print(json.dumps(report))
