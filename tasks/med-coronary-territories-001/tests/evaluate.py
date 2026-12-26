"""Binary verifier for the coronary angiogram review. Standard library only."""

import argparse
import json
from math import sqrt
from pathlib import Path

ANATOMY = tuple(f"A{i:02}" for i in range(1, 17))
LESIONS = tuple(f"L{i:02}" for i in range(1, 25))
CODES = {"1", "2", "3", "4", "5", "6", "7", "8", "9", "11", "12a", "13", "14", "16"}


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("Duplicate key")
    return obj


def invalid_number(value):
    raise ValueError("Non-finite number")


def read_answer(path):
    if not path.is_file() or path.is_symlink():
        raise ValueError("Expected a regular answer file")
    with path.open("rb") as f:
        data = f.read(65537)
    if len(data) > 65536:
        raise ValueError("Answer exceeds 65536 bytes")
    answer = json.loads(
        data.decode("utf-8"),
        object_pairs_hook=unique_object,
        parse_constant=invalid_number,
    )
    if not isinstance(answer, dict) or set(answer) != set(ANATOMY + LESIONS):
        raise ValueError("Expected exactly A01 through A16 and L01 through L24")
    for key in ANATOMY:
        codes = answer[key]
        if (
            not isinstance(codes, list)
            or len(codes) != 5
            or any(not isinstance(x, str) or x not in CODES for x in codes)
        ):
            raise ValueError("Invalid segment code array")
    for key in LESIONS:
        xy = answer[key]
        if xy is None:
            continue
        if (
            not isinstance(xy, list)
            or len(xy) != 2
            or any(type(x) is not int or not 0 <= x <= 511 for x in xy)
        ):
            raise ValueError("Invalid point")
    return answer


def squared_distance(point, box):
    x, y = point
    left, top, width, height = box
    dx = max(0, left - x, x - (left + width))
    dy = max(0, top - y, y - (top + height))
    return dx * dx + dy * dy


def grade(reference, answer):
    codes = {
        key: sum(a == b for a, b in zip(reference[key], answer[key], strict=True))
        for key in ANATOMY
    }
    dist2 = {
        key: squared_distance(answer[key], reference[key])
        for key in LESIONS
        if reference[key] is not None and answer[key] is not None
    }
    controls = sum(reference[key] is None and answer[key] is None for key in LESIONS)
    labels = sum(codes.values())
    hits = sum(d <= 9 for d in dist2.values())
    return {
        "reward": int(labels >= 78 and hits + controls >= 23),
        "correct_segments": labels,
        "correct_lesion_cases": hits + controls,
        "correct_controls": controls,
        "localized_lesions": hits,
        "correct_by_image": codes,
        "distance_to_box_px": {key: round(sqrt(d), 4) for key, d in dist2.items()},
    }


def main():
    parser = argparse.ArgumentParser()
    for name in ("gt", "pred", "reward", "report"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    reference = json.loads(args.gt.read_text(encoding="utf-8"))
    try:
        report = grade(reference, read_answer(args.pred))
    except (OSError, ValueError, RecursionError) as exc:
        report = {"reward": 0, "error": str(exc)}
    args.report.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    args.reward.write_text(str(report["reward"]) + "\n", encoding="ascii")


if __name__ == "__main__":
    main()
