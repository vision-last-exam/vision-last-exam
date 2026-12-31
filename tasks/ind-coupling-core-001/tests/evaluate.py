"""Check every mechanical joint; all legal orientations and equivalent cores are accepted."""

import json
from pathlib import Path
import sys
import numpy as np

GT = np.asarray(json.loads(Path(__file__).with_name("gt.json").read_text()), dtype=int)
LIMIT = 65536


def reject(_):
    raise ValueError("invalid number")


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate key")
    return obj


def world(rows):
    cells = np.zeros((len(rows), 6), int)
    for i, (oid, u, v) in enumerate(rows):
        # For perpendicular signed basis vectors the third axis is fixed,
        # and its sign is the product of signs times the permutation parity.
        a, b = u // 2, v // 2
        c = 3 - a - b
        negative = (u % 2) ^ (v % 2) ^ int((b - a) % 3 == 2)
        w = 2 * c + negative
        cells[i, [u, u ^ 1, v, v ^ 1, w, w ^ 1]] = GT[oid]
    return cells.reshape(10, 10, 10, 6)


def count(cells):
    errors, leaks = [], []
    for axis in range(3):
        plane = np.moveaxis(cells, 2 - axis, 0)
        high = plane[:-1, ..., 2 * axis]
        low = plane[1:, ..., 2 * axis + 1]
        errors.append(int(((high + low != 0) | (low == 0)).sum()))
        leaks.append(
            int((plane[0, ..., 2 * axis + 1] != 0).sum() + (plane[-1, ..., 2 * axis] != 0).sum())
        )
    return errors, leaks


def grade(raw):
    try:
        if len(raw) > LIMIT:
            raise ValueError("size")
        data = json.loads(
            raw.decode("utf-8"), object_pairs_hook=unique, parse_float=reject, parse_constant=reject
        )
        if type(data) is not dict or data.keys() != {"core"}:
            raise ValueError("keys")
        rows = data["core"]
        if type(rows) is not list or len(rows) != 1000:
            raise ValueError("count")
        for r in rows:
            if type(r) is not list or len(r) != 3 or any(type(x) is not int for x in r):
                raise ValueError("pose")
            i, u, v = r
            if not (0 <= i < 1000 and 0 <= u < 6 and 0 <= v < 6 and u // 2 != v // 2):
                raise ValueError("basis")
        if len(set(r[0] for r in rows)) != 1000:
            raise ValueError("inventory")
    except (ValueError, RecursionError, OverflowError):
        return {"valid": False, "reward": 0}
    errors, leaks = count(world(rows))
    return {
        "valid": True,
        "reward": int(not any(errors + leaks)),
        "bad_joins_xyz": errors,
        "open_shell_xyz": leaks,
        "correct_joins": 2700 - sum(errors),
        "sealed_faces": 600 - sum(leaks),
    }


if __name__ == "__main__":
    answer, report, reward = map(Path, sys.argv[1:])
    try:
        with answer.open("rb") as f:
            raw = f.read(LIMIT + 1)
    except OSError:
        raw = b""
    result = grade(raw)
    report.write_text(json.dumps(result) + "\n", encoding="utf-8")
    reward.write_text(str(result["reward"]) + "\n", encoding="ascii")
