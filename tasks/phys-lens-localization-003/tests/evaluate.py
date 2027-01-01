"""Bounded, duplicate-safe, binary coordinate comparison."""

import argparse
import json
import os
from pathlib import Path
import stat

HERE = Path(__file__).resolve().parent


def reject_constant(token):
    raise ValueError(f"invalid constant: {token}")


def unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate key")
    return result


KEY = "counter_image_coords_xy"
RADIUS = 15


def score(answer, expected):
    if type(answer) is not dict or set(answer) != {KEY}:
        return 0
    coords = answer[KEY]
    if type(coords) is not list or len(coords) != 2:
        return 0
    for p in coords:
        if type(p) is not list or len(p) != 2:
            return 0
        if any(type(v) is not int or not 0 <= v < 2048 for v in p):
            return 0
    if coords[0][0] >= coords[1][0]:
        return 0
    return int(
        all(
            (x - u) ** 2 + (y - v) ** 2 <= RADIUS**2
            for (x, y), (u, v) in zip(coords, expected[KEY], strict=True)
        )
    )


def judge(path, expected):
    try:
        if not stat.S_ISREG(path.lstat().st_mode):
            return 0
        with path.open("rb") as f:
            data = f.read(8193)
        if len(data) > 8192:
            return 0
        answer = json.loads(
            data.decode("utf-8"),
            object_pairs_hook=unique,
            parse_constant=reject_constant,
        )
        return score(answer, expected)
    except (OSError, ValueError, RecursionError, OverflowError):
        return 0


def main():
    local = HERE.parent / "environment"
    workspace = Path(os.getenv("VLE_WORKSPACE_DIR", local if local.is_dir() else "/workspace"))
    logs = Path(
        os.getenv(
            "VLE_LOG_DIR", HERE.parent / "authoring/work" if local.is_dir() else "/logs/verifier"
        )
    )
    parser = argparse.ArgumentParser()
    parser.add_argument("--gt", type=Path, default=HERE / "expected.json")
    parser.add_argument("--pred", type=Path, default=workspace / "answer.json")
    parser.add_argument("--reward", type=Path, default=logs / "reward.txt")
    parser.add_argument("--report", type=Path, default=logs / "report.json")
    args = parser.parse_args()
    reward = judge(args.pred, json.loads(args.gt.read_text(encoding="utf-8")))
    for path in (args.report, args.reward):
        path.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps({"reward": reward}) + "\n", encoding="utf-8")
    args.reward.write_text(f"{reward}.0\n", encoding="ascii")
    print("score", reward)


if __name__ == "__main__":
    main()
