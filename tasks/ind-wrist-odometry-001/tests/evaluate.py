"""Paired 3-D wrist accuracy and maximum cumulative distance drift."""

import json
import math
import sys
from pathlib import Path


def table_only(pairs):
    if len(pairs) != 1 or pairs[0][0] != "path":
        raise ValueError("only path is allowed")
    return dict(pairs)


def read(answer):
    with answer.open("rb") as f:
        content = f.read(131073)
    if len(content) > 131072:
        raise ValueError("size")
    obj = json.loads(content.decode("utf-8"), object_pairs_hook=table_only)
    if (
        type(obj) is not dict
        or type(obj["path"]) is not list
        or len(obj["path"]) != 1535
    ):
        raise ValueError("table")
    for row in obj["path"]:
        if type(row) is not list or len(row) != 6:
            raise ValueError("row")
        if any(type(value) is not int or not -1000 <= value <= 1000 for value in row):
            raise ValueError("coordinate")
    return obj["path"]


def counter(rows, s):
    result = [0.0]
    for first, second in zip(rows, rows[1:]):
        step = math.dist(first[s : s + 3], second[s : s + 3])
        result.append(result[-1] + step)
    return result


def metrics(rows, ref):
    start = 0
    paired = 0
    report = []
    unpacked = ref["path"]
    for i, length in enumerate(ref["blocks"]):
        end = start + length
        pred = rows[start:end]
        true = unpacked[start:end]
        wrist = []
        for side in (0, 3):
            ok = [
                math.dist(x[side : side + 3], y[side : side + 3]) <= 25
                for x, y in zip(pred, true, strict=True)
            ]
            act = counter(pred, side)
            want = counter(true, side)
            errors = [abs(x - y) for x, y in zip(act, want, strict=True)]
            bound = max(250.0, 0.05 * want[-1])
            wrist.append(
                dict(
                    within=ok,
                    peak_error_mm=max(errors),
                    limit_mm=bound,
                    drift_ok=max(errors) <= bound,
                )
            )
        both = [
            x and y for x, y in zip(wrist[0]["within"], wrist[1]["within"], strict=True)
        ]
        count = sum(both)
        report.append(
            dict(
                take=i + 11,
                blocks=length,
                paired=count,
                local_ok=4 * count >= 3 * length,
                arms=wrist,
            )
        )
        paired += count
        start = end
    if start != len(rows) or len(unpacked) != start or len(report) != 20:
        raise ValueError("corrupt reference")
    success = paired * 10 >= 9 * start and all(
        z["local_ok"] and all(a["drift_ok"] for a in z["arms"]) for z in report
    )
    return dict(reward=int(success), paired=paired, total=start, takes=report)


def main():
    path, logs = map(Path, sys.argv[1:])
    ref = json.loads(Path(__file__).with_name("gt.json").read_text())
    try:
        rows = read(path)
    except (OSError, ValueError, RecursionError):
        reward = 0
    else:
        reward = metrics(rows, ref)["reward"]
    (logs / "report.json").write_text(json.dumps({"reward": reward}) + "\n")
    (logs / "reward.txt").write_text(str(reward) + "\n")


if __name__ == "__main__":
    main()
