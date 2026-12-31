"""Exact reconstruction. Partial diagnostics never change the binary reward."""

import json
import os
import stat
import sys
from pathlib import Path


def reject(*_):
    raise ValueError("Only arrays and integer tokens are allowed")


def valid(chain):
    if type(chain) is not list or len(chain) != 22:
        return False
    for i, row in enumerate(chain):
        if type(row) is not list or len(row) != (4 if i < 21 else 1):
            return False
        if any(type(x) is not int for x in row[:2]):
            return False
        for starts in row[2:]:
            if type(starts) is not list or len(starts) != 7:
                return False
            if any(type(x) is not int or not 0 <= x <= 19 for x in starts):
                return False
            if len({s + d for s in starts for d in (0, 1)}) != 14:
                return False
    return sorted(row[0] for row in chain) == list(range(1, 23)) and sorted(
        row[1] for row in chain[:-1]
    ) == list(range(1, 22))


def read(path):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as f:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise ValueError
        obj = json.loads(
            f.read().decode("utf-8"),
            object_pairs_hook=reject,
            parse_float=reject,
            parse_constant=reject,
        )
    if not valid(obj):
        raise ValueError
    return obj


def links(data):
    return {j: (i, n[0], x, y) for (i, j, x, y), n in zip(data, data[1:])}


def score(gt, pred):
    report = {
        "valid_format": False,
        "reward": 0,
        "correct_points": 0,
        "exact_rows": 0,
        "fraction": 0.0,
    }
    try:
        p = read(pred)
    except (OSError, ValueError, TypeError, OverflowError, RecursionError, MemoryError):
        report["error"] = "Missing, unreadable or invalid answer"
        return report
    report.update(
        valid_format=True,
        reward=int(p == gt),
        exact_rows=sum(a == b for a, b in zip(p, gt)),
    )
    q = links(p)
    details = []
    for j, (a, b, x, y) in sorted(links(gt).items()):
        i, k, u, v = q[j]
        dv = [abs(m - n) for m, n in zip(x, u)]
        da = [abs(m - n) for m, n in zip(y, v)]
        details.append(
            dict(
                bridge=j,
                picture_parent=i == a,
                sound_parent=k == b,
                picture_hits=dv.count(0),
                sound_hits=da.count(0),
                picture_abs_error=dv,
                sound_abs_error=da,
                complete=(i == a and k == b and u == x and v == y),
            )
        )
    total = sum(d["complete"] for d in details)
    report.update(bridges=details, correct_points=total, fraction=total / 21)
    return report


if __name__ == "__main__":
    root, out = map(Path, sys.argv[1:])
    out.mkdir(exist_ok=True, parents=True)
    key = json.loads(Path(__file__).with_name("gt.json").read_text())["chain"]
    assert valid(key)
    report = score(key, root / "answer.json")
    (out / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    (out / "reward.txt").write_text(str(report["reward"]) + "\n")
