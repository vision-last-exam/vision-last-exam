"""Grade one bounded JSON file. Missing or malformed attempts get zero."""

import json
import sys
from pathlib import Path

import numpy as np


def unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate key")
    return result


def reject(token):
    raise ValueError("not an integer")


def load(path):
    with path.open("rb") as src:
        data = src.read(4097)
    if len(data) > 4096:
        raise ValueError("file too large")
    return json.loads(
        data.decode("utf8"),
        object_pairs_hook=unique,
        parse_float=reject,
        parse_constant=reject,
    )


def main():
    attempt, reference, result, report = map(Path, sys.argv[1:])
    truth = json.loads(reference.read_text(encoding="utf8"))
    try:
        reward, details = evaluate(load(attempt), truth)
    except (OSError, ValueError, TypeError, KeyError, RecursionError, OverflowError):
        reward, details = 0, {}
    result.write_text(str(int(reward)) + "\n", encoding="ascii")
    report.write_text(json.dumps({"reward": int(reward), **details}) + "\n")


from itertools import combinations


def openings(corners, pitch=12.0):
    # Each entry of u is a [corner, heading] table for one rectangle.
    angles = np.deg2rad(np.arange(601) / 10.0)
    u = np.asarray(corners) @ np.stack([-np.sin(angles), np.cos(angles)])
    low, high = u.min(axis=1), u.max(axis=1)
    for move in combinations(range(1, 13), 3):
        if min(np.diff(move)) < 2:
            continue
        keep = [i for i in range(14) if i not in move]
        left = np.maximum.reduce(
            [
                high[[j for j in keep if j < i]].max(axis=0) - pitch * k
                for k, i in enumerate(move)
            ]
        )
        right = np.minimum.reduce(
            [
                low[[j for j in keep if j > i]].min(axis=0) - pitch * k
                for k, i in enumerate(move)
            ]
        )
        mid = np.clip(np.rint((left + right) * 500), -100000, 100000) / 1000
        width = 2 * np.minimum(mid - left, right - mid)
        yield "".join(chr(i + 65) for i in move), left, right, width


def evaluate(answer, truth):
    if type(answer) is not dict or set(answer) != {"move", "heading", "offset"}:
        return 0, {}
    move, h, mm = (answer[k] for k in ("move", "heading", "offset"))
    if type(move) is not str or type(h) is not int or type(mm) is not int:
        return 0, {}
    if not (0 <= h <= 600 and -100000 <= mm <= 100000):
        return 0, {}
    best, achieved = -np.inf, None
    for letters, left, right, width in openings(truth):
        best = max(best, width.max())
        if letters == move:
            achieved = 2 * min(mm / 1000 - left[h], right[h] - mm / 1000)
    if achieved is None:
        return 0, {}
    return int(achieved >= best - 0.55 - 1e-9), {"width_m": float(achieved)}


if __name__ == "__main__":
    main()
