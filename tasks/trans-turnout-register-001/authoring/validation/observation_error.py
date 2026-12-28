"""Recheck image readings and sensitivity using the frozen key. No model calls."""

import csv
from itertools import product
from math import dist
from pathlib import Path
import sys

import numpy as np
from scipy.optimize import brentq

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "solution")]
import replay
import solve


def flatten(groups):
    return {name: item for g in groups for name, item in g["surveys"].items()}


def describe(label, errors, limit):
    values = list(errors.values())
    misses = [k for k, value in errors.items() if value > limit]
    median, p95, largest = np.percentile(values, [50, 95, 100])
    print(f"{label}: {len(values)-len(misses)}/{len(values)}, median {median:.3f}, "
          f"p95 {p95:.3f}, max {largest:.5f}, outside {misses}")


def rails(gt, oracle):
    with (HERE / "rail_readings.csv").open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    ys = replay.load(replay.ASSETS / "rows.json")
    samples = {(row["far"], int(row["y"]), row["role"]): row for row in rows}
    assert len(rows) == len(samples) == 340
    errors = {name: {} for name in ("profile", "ruler", "ridge", "repeat")}
    spacing = []
    for name, item in gt.items():
        for i, y in enumerate(ys[name]):
            row = item["rails"][i]
            spacing.extend(np.diff(sorted(row)))
            for j, role in enumerate(("LL", "LR", "RL", "RR")):
                sample = samples[name, y, role]
                assert float(sample["ruler"]) == oracle[name]["rails"][i][j]
                for label in errors:
                    errors[label][f"{name}/{y}/{role}"] = abs(float(sample[label]) - row[j])
    assert len(spacing) == 85 * 3 and min(spacing) > 2 * 8
    print("Minimum rounded center separation:", min(spacing))
    for label, values in errors.items():
        describe(label, values, 8)


def crossings(gt, oracle):
    records = replay.load(HERE / "records.json")
    controls = replay.load(HERE / "rail_points.json")
    trial = flatten(replay.load(HERE.parent / "astra-xhigh/current/answer.json"))
    errors = {label: {} for label in ("oracle", "current", "current continuous")}
    shifts = {d: [] for d in (0.5, 1, 1.5, 2, 2.5)}
    for name, v in records.items():
        src = controls[name]
        x0, y0 = v["crop_xyxy"][:2]
        ref = gt[name]["crossing"]
        _, left, right, _ = replay.curves(v, src)
        low, high = sorted(mark["y"] for mark in src["switch"]["marks"])
        grid = np.arange(high - 2, low - 50, -1)
        q = grid[np.flatnonzero(np.diff(np.sign(left(grid) - right(grid))))[0]]
        y = brentq(lambda t: left(t) - right(t), q - 1, q)
        center = (float(left(y)) - x0, y - y0)
        assert list(map(round, center)) == ref
        point = trial[name]["crossing"]
        errors["oracle"][name] = dist(oracle[name]["crossing"], ref)
        errors["current"][name] = dist(point, ref)
        errors["current continuous"][name] = dist(point, center)
        if name == "F34.png":
            print("F34 continuous, integer key, submitted:", center, ref, point)
        # Translate each projected inner rail independently in the local window.
        assert max(left.x[0], right.x[0]) <= y - 8 < y + 8 <= min(left.x[-1], right.x[-1])
        for d, values in shifts.items():
            for a, b in product((-d, d), repeat=2):
                ry = brentq(lambda t: left(t) + a - right(t) - b, y - 8, y + 8)
                moved = (float(left(ry)) + a - x0, ry - y0)
                values.append((dist(center, moved), dist(ref, moved), name))
    assert len(records) == 49
    for label, values in errors.items():
        describe(label, values, 4)
    for d, values in shifts.items():
        assert len(values) == 196
        worst = max(values, key=lambda v: v[1])
        print(f"offset +/-{d}: max motion {max(values)[0]:.5f}, "
              f"max distance to integer key {worst[1]:.5f} ({worst[2]}), "
              f"outside {sum(v[1] > 4 for v in values)}/196")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O to keep assertions enabled.")
    result = flatten(solve.register(replay.ASSETS))
    key = flatten(replay.load(replay.GT))
    rails(key, result)
    crossings(key, result)
