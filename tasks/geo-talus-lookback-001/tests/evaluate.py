#!/usr/bin/env python3
"""Score the eight stone locations."""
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
    raise BadAnswer(f"{text} is not a finite number")


def coordinate(value, limit, where):
    if type(value) not in (int, float) or (type(value) is float and not math.isfinite(value)):
        raise BadAnswer(f"{where} must be a finite number")
    if not 0 <= value < limit:
        raise BadAnswer(f"{where} lies outside the photograph")
    return value


def read_answer(path, gt):
    stones, (width, height) = gt["stones"], gt["image_size"]
    if not path.is_file():
        raise BadAnswer("answer.json was not found")
    if path.stat().st_size > 200_000:
        raise BadAnswer("answer.json is too large")
    try:
        answer = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=_object, parse_constant=_constant)
    except BadAnswer:
        raise
    except (ValueError, RecursionError) as exc:
        raise BadAnswer(f"not valid JSON ({type(exc).__name__})") from None
    if not isinstance(answer, dict) or set(answer) != set(stones):
        raise BadAnswer(f"the top level must be an object with exactly the keys {', '.join(sorted(stones))}")
    found = {}
    for name, item in answer.items():
        if not isinstance(item, dict) or set(item) != {"x", "y"}:
            raise BadAnswer(f"{name} must be an object with exactly the keys x and y")
        found[name] = (coordinate(item["x"], width, f"{name}: x"), coordinate(item["y"], height, f"{name}: y"))
    return found


def gap(point, outline):
    """Distance to the filled polygon in pixels."""
    x, y = point
    inside, best = False, math.inf
    for (ax, ay), (bx, by) in zip(outline, outline[1:] + outline[:1]):
        if (ay > y) != (by > y) and x < ax + (y - ay) * (bx - ax) / (by - ay):
            inside = not inside
        dx, dy = bx - ax, by - ay
        t = min(1.0, max(0.0, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy)))
        best = min(best, math.hypot(x - ax - t * dx, y - ay - t * dy))
    return 0.0 if inside else best


def hit(point, name, gt):
    """Only a unique nearest target can score."""
    away = {n: gap(point, s["outline"]) for n, s in gt["stones"].items() if s["photo"] == gt["stones"][name]["photo"]}
    own = away.pop(name)
    return own <= gt["margin_px"] and own < min(away.values(), default=math.inf)


def main(gt_path, answer_path, out_dir):
    gt = json.loads(Path(gt_path).read_text(encoding="utf-8"))
    out = Path(out_dir)
    try:
        found = read_answer(Path(answer_path), gt)
        result = {name: hit(found[name], name, gt) for name in gt["stones"]}
        reward = int(all(result.values()))
        note = {"reward": reward, "solved": sum(result.values()), "stones": len(result), "per_stone": result}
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
