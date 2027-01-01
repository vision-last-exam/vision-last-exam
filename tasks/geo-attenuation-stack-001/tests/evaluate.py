"""Measure only the six published projections. No reference volume is read."""

from pathlib import Path
import json
import re
import sys

import numpy as np

GT = {
    k: np.asarray(v, np.int64)
    for k, v in json.loads(Path(__file__).with_name("gt.json").read_text()).items()
}
LIMIT = 524288


def unique(pairs):
    data = dict(pairs)
    if len(data) != len(pairs):
        raise ValueError("duplicate key")
    return data


def reject(_):
    raise ValueError("invalid number")


def diagonal(v):
    # Each output row is the sequence of antidiagonal sums in one slice.
    out = np.zeros((64, 127), np.int64)
    for j in range(64):
        out[:, j : j + 64] += v[:, j, :]
    return out


def project(v):
    return {
        "A": v.sum(axis=0),
        "B": v.sum(axis=1),
        "C": v.sum(axis=2),
        "D": diagonal(v),
        "E": diagonal(v.transpose(1, 0, 2)),
        "F": diagonal(v.transpose(2, 0, 1)),
    }


def grade(raw):
    try:
        if len(raw) > LIMIT:
            raise ValueError("oversize")
        obj = json.loads(
            raw.decode("utf-8"), object_pairs_hook=unique, parse_float=reject, parse_constant=reject
        )
        if type(obj) is not dict or obj.keys() != {"sheets"}:
            raise ValueError("key set")
        sheets = obj["sheets"]
        if type(sheets) is not list or len(sheets) != 64:
            raise ValueError("sheet count")
        if any(type(s) is not str or not re.fullmatch("[01]{4096}", s) for s in sheets):
            raise ValueError("occupancy")
    except (ValueError, RecursionError, OverflowError):
        return {"valid": False, "reward": 0}
    volume = np.frombuffer("".join(sheets).encode("ascii"), np.uint8).reshape(64, 64, 64) - 48
    views = {}
    for key, panel in project(volume.astype(np.int64)).items():
        delta = np.abs(panel - GT[key])
        views[key] = {
            "different": int(np.count_nonzero(delta)),
            "absolute": int(delta.sum()),
            "maximum": int(delta.max()),
        }
    missed = sum(v["different"] for v in views.values())
    return {
        "valid": True,
        "reward": int(missed == 0),
        "material": int(volume.sum()),
        "mismatches": missed,
        "views": views,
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
