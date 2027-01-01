#!/usr/bin/env python3
"""Deterministic all-or-nothing grader for dense bacterial lineage tracking.

Reads only the submitted /workspace/answer.json and the bundled tests/gt.json.
Uses exact decimal arithmetic throughout (no float conversions, no network).
"""
from __future__ import annotations

import argparse
import json
from decimal import Decimal, DecimalException
from fractions import Fraction
from pathlib import Path

MAX_BYTES = 262144
MAX_CLIPS = 16
MAX_FOUNDERS = 16
MAX_DESCENDANTS = 64
FRAME_SIDE = 448


def reject_constant(_):
    raise ValueError("non-finite number")


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if not isinstance(key, str) or key != key.strip() or key in result:
            raise ValueError("duplicate or padded key")
        result[key] = value
    return result


def load(path: Path):
    if path.is_symlink() or not path.is_file():
        raise ValueError("expected a regular JSON file")
    raw = path.read_bytes()
    if len(raw) > MAX_BYTES:
        raise ValueError("answer too large")
    return json.loads(raw.decode("utf-8"), object_pairs_hook=unique_keys,
                      parse_float=Decimal, parse_int=Decimal, parse_constant=reject_constant)


def require(ok):
    if not ok:
        raise ValueError("invalid answer")


def number(value, signed=True):
    require(isinstance(value, Decimal) and value.is_finite())
    require(value.as_tuple().exponent >= -1000)
    require(value.copy_abs() <= Decimal(1_000_000))
    if not signed:
        require(value == value.to_integral_value())
    return value


def as_int(value):
    number(value)
    require(value == value.to_integral_value())
    require(Decimal(-1) <= value <= Decimal(1_000_000))
    return int(value)


def fields(value, expected):
    require(isinstance(value, dict))
    require(set(value) == set(expected))
    return value


def centroid_pairs(value, expected_count):
    require(isinstance(value, list) and len(value) == expected_count)
    out = []
    for item in value:
        require(isinstance(item, list) and len(item) == 2)
        x, y = number(item[0]), number(item[1])
        require(0 <= x < FRAME_SIDE and 0 <= y < FRAME_SIDE)
        out.append((Fraction(x), Fraction(y)))
    return out


def match(pred, truth, tol: Fraction):
    if len(pred) != len(truth):
        return False
    edges = [[j for j, (tx, ty) in enumerate(truth)
              if (px - tx) ** 2 + (py - ty) ** 2 <= tol ** 2]
             for px, py in pred]
    owner = {}

    def augment(i, seen):
        for j in edges[i]:
            if j in seen:
                continue
            seen.add(j)
            if j not in owner or augment(owner[j], seen):
                owner[j] = i
                return True
        return False

    return all(augment(i, set()) for i in range(len(pred)))


def grade(answer, gt):
    require(isinstance(answer, dict) and set(answer) == {"clips"})
    clips = answer["clips"]
    truth_clips = gt["clips"]
    require(isinstance(clips, dict) and len(clips) <= MAX_CLIPS)
    require(set(clips) == set(truth_clips))
    tol = Fraction(gt["centroid_tolerance_px"])
    for clip, ctruth in truth_clips.items():
        clip_value = clips[clip]
        fields(clip_value, {"founders"})
        founders = clip_value["founders"]
        require(isinstance(founders, dict) and len(founders) <= MAX_FOUNDERS)
        require(set(founders) == set(ctruth["founders"]))
        for fid, ftruth in ctruth["founders"].items():
            record = founders[fid]
            fields(record, {"division_count", "first_division_frame",
                            "final_descendants", "final_centroids"})
            division_count = as_int(record["division_count"])
            first_frame = as_int(record["first_division_frame"])
            descendants = as_int(record["final_descendants"])
            require(0 <= division_count <= MAX_DESCENDANTS)
            require(0 <= descendants <= MAX_DESCENDANTS)
            require(-1 <= first_frame <= 1_000_000)
            if division_count != ftruth["division_count"]:
                return False
            if descendants != ftruth["final_descendants"]:
                return False
            if abs(first_frame - ftruth["first_division_frame"]) > 1:
                return False
            pred = centroid_pairs(record["final_centroids"], descendants)
            truth = [(Fraction(Decimal(x)), Fraction(Decimal(y)))
                     for x, y in ftruth["final_centroids"]]
            if not match(pred, truth, tol):
                return False
    return True


def main():
    parser = argparse.ArgumentParser()
    for name in ("gt", "pred", "reward", "report"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    gt = load(args.gt)
    try:
        reward = int(grade(load(args.pred), gt))
    except (OSError, ValueError, DecimalException, RecursionError):
        reward = 0
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.reward.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps({"reward": reward}, indent=2) + "\n", encoding="utf-8")
    args.reward.write_text(f"{reward}\n", encoding="ascii")
    print(json.dumps({"reward": reward}))


if __name__ == "__main__":
    main()
