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


def evaluate(answer, truth):
    if type(answer) is not dict or set(answer) != {"trail"}:
        return 0, {}
    trail = answer["trail"]
    if type(trail) is not list or len(trail) != 14:
        return 0, {}
    for xy in trail:
        if type(xy) is not list or len(xy) != 2:
            return 0, {}
        if not all(type(v) is int and 0 <= v < n for v, n in zip(xy, (1920, 1080))):
            return 0, {}
    delta = np.asarray(trail, dtype=float) - truth["trail"]
    rms = float(np.sqrt(np.mean(np.sum(delta**2, axis=1))))
    return int(rms <= 18 + 1e-9), {"rms_px": rms}


if __name__ == "__main__":
    main()
