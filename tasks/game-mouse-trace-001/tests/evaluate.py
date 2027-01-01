"""Offline trajectory agreement in position and first differences."""
import argparse
import json
import math
from decimal import Decimal
from pathlib import Path


MAX_BYTES = 262144
POSITION_MIN = 0.80
CHANGE_MIN = 0.65


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate label")
        result[key] = value
    return result


def reject_constant(token):
    raise ValueError("non-standard JSON constant")


def read(path, reference=None):
    if path.is_symlink() or not path.is_file():
        raise ValueError("expected a regular file")
    with path.open("rb") as stream:
        data = stream.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError("file too large")
    tracks = json.loads(data.decode("utf-8"), object_pairs_hook=unique,
                        parse_int=Decimal, parse_float=Decimal, parse_constant=reject_constant)
    if not isinstance(tracks, dict) or not tracks:
        raise ValueError("expected labeled tracks")
    if reference is not None and tracks.keys() != reference.keys():
        raise ValueError("incorrect labels")
    for key, rows in tracks.items():
        if not isinstance(rows, list) or len(rows) < 2:
            raise ValueError("expected a sequence of points")
        if reference is not None and len(rows) != len(reference[key]):
            raise ValueError("incorrect point count")
        for point in rows:
            if not isinstance(point, list) or len(point) != 2:
                raise ValueError("expected an XY pair")
            if any(type(x) is not Decimal or not -1000000 <= x <= 1000000 for x in point):
                raise ValueError("invalid coordinate")
        if rows[0] != [0, 0]:
            raise ValueError("incorrect origin")
        tracks[key] = [(float(x), float(y)) for x, y in rows]
    return tracks


def agreement(pred, ref):
    pairs = [(x, y) for p, q in zip(pred, ref) for x, y in zip(p, q)]
    num = 2 * math.fsum(x * y for x, y in pairs)
    den = math.fsum(v * v for pair in pairs for v in pair)
    return num / den if den else 1.0


def differences(points):
    return [(x - a, y - b) for (a, b), (x, y) in zip(points, points[1:])]


def vertical(points):
    return [(0.0, y) for _, y in points]


def grade(pred, ref):
    scores = {}
    for key, expected in ref.items():
        path = pred[key]
        delta, target = differences(path), differences(expected)
        scores[key] = {
            "position": agreement(path, expected),
            "change": agreement(delta, target),
            "vertical_position": agreement(vertical(path), vertical(expected)),
            "vertical_change": agreement(vertical(delta), vertical(target)),
        }
    means = {"mean_" + name: math.fsum(v[name] for v in scores.values()) / len(scores)
             for name in ("position", "change", "vertical_position", "vertical_change")}
    passed = (means["mean_position"] >= POSITION_MIN and means["mean_change"] >= CHANGE_MIN
              and means["mean_vertical_position"] > 0 and means["mean_vertical_change"] > 0
              and all(v["position"] > 0 for v in scores.values()))
    return {"reward": int(passed), **means, "tracks": scores}


def main():
    parser = argparse.ArgumentParser()
    for name in ("pred", "gt", "reward", "report"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    ref = read(args.gt)
    try:
        report = grade(read(args.pred, ref), ref)
    except (OSError, ValueError, ArithmeticError, RecursionError, TypeError):
        report = {"reward": 0, "invalid": True}
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.reward.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, allow_nan=False) + "\n", encoding="utf-8")
    args.reward.write_text(str(report["reward"]) + "\n", encoding="ascii")


if __name__ == "__main__":
    main()
