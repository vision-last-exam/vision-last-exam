#!/usr/bin/env python3
"""Verifier for geo-survey-standpoint-001 (offline, deterministic, reward 0 or 1).

A photo is solved when the aerial image is the right one, the position is at most `radius_px` and
the heading at most `heading_deg` from the true one. The reward is 1 only if all photos are solved.
A missing or malformed answer is judged: reward 0, exit code 0.
"""
import json
import math
import sys
from pathlib import Path


ROUNDING = 1e-6  # an answer exactly on the limit counts


class BadAnswer(Exception):
    """The submission does not follow the required format."""


def _object(pairs):
    seen = dict(pairs)
    if len(seen) != len(pairs):
        raise BadAnswer("a key is repeated")
    return seen


def _constant(text):
    raise BadAnswer(f"{text} is not a finite number")


def number(value, limit, where):
    if type(value) not in (int, float) or abs(value) > 1e6 or not math.isfinite(value):
        raise BadAnswer(f"{where} must be a finite number")
    if not 0 <= value < limit:
        raise BadAnswer(f"{where} must lie in [0, {limit})")
    return value


def read_answer(path, gt):
    photos, (width, height) = gt["photos"], gt["image_size"]
    names = {f"A{i:02d}" for i in range(1, gt["aerial_images"] + 1)}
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
    if not isinstance(answer, dict) or set(answer) != set(photos):
        raise BadAnswer(f"the top level must be an object with exactly the keys {', '.join(sorted(photos))}")
    found = {}
    for photo, item in answer.items():
        if not isinstance(item, dict) or set(item) != {"aerial", "x", "y", "heading"}:
            raise BadAnswer(f"{photo} must be an object with exactly the keys aerial, x, y and heading")
        if not isinstance(item["aerial"], str) or item["aerial"] not in names:
            raise BadAnswer(f"{photo}: aerial must be the name of an aerial image")
        position = number(item["x"], width, f"{photo}: x"), number(item["y"], height, f"{photo}: y")
        found[photo] = (item["aerial"], *position, number(item["heading"], 360, f"{photo}: heading"))
    return found


def judge(found, gt):
    result = {}
    for photo, truth in gt["photos"].items():
        aerial, x, y, heading = found[photo]
        turn = abs(heading - truth["heading"]) % 360
        right = aerial == truth["aerial"]
        near = right and math.hypot(x - truth["x"], y - truth["y"]) <= gt["radius_px"] + ROUNDING
        aligned = right and min(turn, 360 - turn) <= gt["heading_deg"] + ROUNDING
        result[photo] = {"aerial": right, "position": near, "heading": aligned, "solved": near and aligned}
    return result


def main(gt_path, answer_path, out_dir):
    gt = json.loads(Path(gt_path).read_text(encoding="utf-8"))
    out = Path(out_dir)
    try:
        result = judge(read_answer(Path(answer_path), gt), gt)
        reward = int(all(r["solved"] for r in result.values()))
        note = {"reward": reward, "solved": sum(r["solved"] for r in result.values()), "photos": len(result), "per_photo": result}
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
