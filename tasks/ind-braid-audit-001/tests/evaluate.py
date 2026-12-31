"""Grade only the primary program in course and entry order."""

import json
import stat
import sys
from pathlib import Path

MAX_BYTES = 65_536


def reject(value):
    raise ValueError("Invalid number")


def unique(items):
    obj = dict(items)
    if len(items) != len(obj):
        raise ValueError("Repeated key")
    return obj


def read(path):
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_size > MAX_BYTES:
        raise ValueError("Invalid file")
    with path.open("rb") as stream:
        data = stream.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError("Oversized file")
    obj = json.loads(
        data.decode("utf-8"),
        parse_int=reject,
        parse_float=reject,
        parse_constant=reject,
        object_pairs_hook=unique,
    )
    if type(obj) is not dict or set(obj) != {"primary"}:
        raise ValueError("Expected only the primary record")
    rows = obj["primary"]
    if type(rows) is not list or len(rows) != 172:
        raise ValueError("Expected 172 courses")
    if any(
        type(row) is not str or len(row) != 32 or set(row) - {"+", "-"} for row in rows
    ):
        raise ValueError("Invalid sign sequence")
    return obj


if __name__ == "__main__":
    gt, pred, reward_path, report_path = map(Path, sys.argv[1:])
    target = read(gt)
    try:
        submitted = read(pred)
    except (ValueError, OSError, RecursionError, OverflowError):
        report = {"valid_format": False, "reward": 0}
    else:
        report = {"valid_format": True, "reward": int(submitted == target)}
    report["task"] = "vle/ind-braid-audit-001"
    report["passed"] = bool(report["reward"])
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    reward_path.write_text(str(report["reward"]) + "\n", encoding="ascii")
    print(json.dumps(report))
