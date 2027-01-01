#!/usr/bin/env python3
"""Score the points where seven old shorelines cross their lines."""
import json
import math
import sys
from pathlib import Path


class BadAnswer(Exception):
    pass


def _object(pairs):
    seen = dict(pairs)
    if len(seen) != len(pairs):
        raise BadAnswer("a key is repeated")
    return seen


def _constant(text):
    raise BadAnswer(f"{text} is not a coordinate")


def read_answer(path, names):
    if not path.is_file():
        raise BadAnswer("answer.json was not found")
    if path.stat().st_size > 100_000:
        raise BadAnswer("answer.json is too large")
    try:
        answer = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=_object, parse_constant=_constant)
    except BadAnswer:
        raise
    except (ValueError, RecursionError) as exc:
        raise BadAnswer(f"not valid JSON ({type(exc).__name__})") from None
    if not isinstance(answer, dict) or set(answer) != set(names):
        raise BadAnswer(f"the top level must be an object with exactly the {len(names)} shoreline names as keys")
    for name, point in answer.items():
        if not isinstance(point, list) or len(point) != 2 or any(type(v) not in (int, float) or not abs(v) < 1e5 for v in point):
            raise BadAnswer(f"{name} must be [x, y]")
    return answer


def on_line(point, start, end):
    """Distance of a point from the line and its position along it, both in pixels."""
    length = math.dist(start, end)
    ux, uy = (end[0] - start[0]) / length, (end[1] - start[1]) / length
    dx, dy = point[0] - start[0], point[1] - start[1]
    along = min(max(dx * ux + dy * uy, 0.0), length)
    return math.hypot(dx - along * ux, dy - along * uy), along


def main(gt_path, answer_path, out_dir):
    gt = json.loads(Path(gt_path).read_text(encoding="utf-8"))
    out = Path(out_dir)
    try:
        answer = read_answer(Path(answer_path), gt["lines"])
        right = {}
        for name, line in gt["lines"].items():
            away, along = on_line(answer[name], line["start"], line["end"])
            right[name] = away <= gt["reach"] and line["pass"][0] <= along <= line["pass"][1]
        reward = int(all(right.values()))
        note = {"reward": reward, "right": sum(right.values()), "lines": len(right), "each": right}
    except BadAnswer as exc:
        reward = 0
        note = {"reward": 0, "rejected": str(exc)}
    except OSError:
        reward = 0
        note = {"reward": 0, "rejected": "could not read answer.json"}
    (out / "report.json").write_text(json.dumps(note, indent=1) + "\n", encoding="utf-8")
    (out / "reward.txt").write_text(f"{reward}\n", encoding="utf-8")
    print(json.dumps(note))


if __name__ == "__main__":
    main(*sys.argv[1:4])
