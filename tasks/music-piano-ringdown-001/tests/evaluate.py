"""Check each driver as an unordered pair, with whole-trial uniqueness of records."""

import json
import os
from pathlib import Path
import stat
import sys


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate key")
    return obj


def reject(_):
    raise ValueError("expected JSON integer tokens")


def array(x, n):
    if type(x) is not list or len(x) != n:
        raise ValueError(f"expected {n} entries")
    return x


def read(path):
    fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
    with os.fdopen(fd, "rb") as f:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise ValueError("expected regular file")
        raw = f.read(65537)
    if len(raw) > 65536:
        raise ValueError("file too large")
    obj = json.loads(
        raw.decode("utf-8"),
        object_pairs_hook=unique,
        parse_constant=reject,
        parse_float=reject,
    )
    if type(obj) is not dict or set(obj) != {"runs"}:
        raise ValueError("expected only runs")
    for run in array(obj["runs"], 12):
        seen = set()
        for site in array(run, 12):
            for row in array(site, 2):
                k, d = array(row, 2)
                if type(k) is not int or not 1 <= k <= 32 or k in seen:
                    raise ValueError("invalid or repeated record")
                if type(d) is not int or not 0 <= d <= 15:
                    raise ValueError("invalid tick")
                seen.add(k)
    return obj["runs"]


def grade(pred, ref):
    points = ids = sites = runs = 0
    details = []
    for i, (out, truth) in enumerate(zip(pred, ref), 1):
        events = []
        hits = 0
        for j, (pairs, expected) in enumerate(zip(out, truth), 1):
            got = dict(pairs)
            errors = [abs(got[k] - d) if k in got else None for k, d in expected]
            n = errors.count(0)
            hits += n
            ids += 2 - errors.count(None)
            sites += int(n == 2)
            events.append(
                dict(
                    driver=j,
                    correct=n,
                    expected=expected,
                    predicted=pairs,
                    absolute_tick_errors_in_expected_order=errors,
                )
            )
        runs += int(hits == 24)
        points += hits
        details.append(dict(trial=i, hits=hits, drivers=events))
    return dict(
        valid_format=True,
        correct_points=points,
        total_points=288,
        correct_ids=ids,
        correct_sites=sites,
        correct_runs=runs,
        continuous_score=points / 288,
        reward=int(points == 288),
        trials=details,
    )


def main():
    pred, ref, reward, report = map(Path, sys.argv[1:])
    truth = read(ref)
    try:
        result = grade(read(pred), truth)
    except (ValueError, OSError, RecursionError, OverflowError) as exc:
        result = dict(
            valid_format=False,
            error=str(exc)[:150],
            correct_points=0,
            total_points=288,
            correct_ids=0,
            correct_sites=0,
            correct_runs=0,
            continuous_score=0.0,
            reward=0,
        )
    report.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    reward.write_text(str(result["reward"]) + "\n")


if __name__ == "__main__":
    main()
