#!/usr/bin/env python3
"""Score catchment outlines on a 5 m grid."""
import json
import math
import sys
from itertools import accumulate
from pathlib import Path

STEP = 5


class BadAnswer(Exception):
    pass


def _object(pairs):
    seen = dict(pairs)
    if len(seen) != len(pairs):
        raise BadAnswer("a key is repeated")
    return seen


def _constant(text):
    raise BadAnswer(f"{text} is not a coordinate")


def outline(value, gauge, most, size):
    if not isinstance(value, list) or not 3 <= len(value) <= most:
        raise BadAnswer(f"{gauge} must be a list of 3 to {most} points")
    for point in value:
        if not isinstance(point, list) or len(point) != 2 or any(type(v) not in (int, float) or not 0 <= v < size for v in point):
            raise BadAnswer(f"every point of {gauge} must be [x, y] with both coordinates in [0, {size})")
    return value


def read_answer(path, gt):
    if not path.is_file():
        raise BadAnswer("answer.json was not found")
    if path.stat().st_size > 1_000_000:
        raise BadAnswer("answer.json is too large")
    try:
        answer = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=_object, parse_constant=_constant)
    except BadAnswer:
        raise
    except (ValueError, RecursionError) as exc:
        raise BadAnswer(f"not valid JSON ({type(exc).__name__})") from None
    if not isinstance(answer, dict) or set(answer) != set(gt["outlines"]):
        raise BadAnswer(f"the top level must be an object with exactly the {len(gt['outlines'])} gauge names as keys")
    return {gauge: outline(value, gauge, gt["most_points"], gt["size"]) for gauge, value in answer.items()}


def crossings(points, y):
    """Sorted intersections with a scanline."""
    found = []
    for (x0, y0), (x1, y1) in zip(points, points[1:] + points[:1]):
        if (y0 <= y) != (y1 <= y):
            found.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
    return sorted(found)


def wrong_ground(points, reference, y, side):
    """Symmetric difference along one grid row."""
    change = [0] * (side + 1)
    for x in crossings(points, y) + crossings(reference, y):
        change[min(max(math.ceil((x - STEP // 2) / STEP), 0), side)] ^= 1
    wrong, now = [], 0
    for turn in change[:side]:
        now ^= turn
        wrong.append(now)
    return wrong


def worst_share(points, reference, size, radius):
    """Maximum error fraction over grid-centred discs."""
    side, reach = size // STEP, radius // STEP
    widths = [math.isqrt(reach * reach - k * k) for k in range(reach + 1)]
    empty = [0] * side
    sums = []  # Row sums for each half-width of the disc.
    for row in range(side):
        wrong = wrong_ground(points, reference, STEP * row + STEP // 2, side)
        if any(wrong):
            total = [0] * (reach + 1) + list(accumulate(wrong))
            total += total[-1:] * reach
            sums.append([[b - a for a, b in zip(total[reach - w:], total[reach + w + 1:reach + w + 1 + side])] for w in widths])
        else:
            sums.append([empty] * (reach + 1))
    sums = [[empty] * (reach + 1)] * reach + sums + [[empty] * (reach + 1)] * reach
    most = max(max(map(sum, zip(*(sums[row + k][abs(k)] for k in range(-reach, reach + 1))))) for row in range(reach, reach + side))
    return most / (2 * sum(2 * w + 1 for w in widths) - 2 * widths[0] - 1)


def main(gt_path, answer_path, out_dir):
    gt = json.loads(Path(gt_path).read_text(encoding="utf-8"))
    out = Path(out_dir)
    try:
        found = read_answer(Path(answer_path), gt)
        shares = {gauge: worst_share(found[gauge], true, gt["size"], gt["radius"]) for gauge, true in gt["outlines"].items()}
        right = [share <= gt["share"] for share in shares.values()]
        reward = int(all(right))
        note = {"reward": reward, "right": sum(right), "gauges": len(right), "worst_share": {gauge: round(share, 4) for gauge, share in shares.items()}}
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
