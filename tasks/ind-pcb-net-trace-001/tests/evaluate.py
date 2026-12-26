"""Offline, all-or-nothing grading of PCB connections and ordered via centers."""

import argparse
import json
from pathlib import Path

WIDTH, HEIGHT = 7017, 4959
RADIUS = 8
MAX_BYTES = 64 * 1024


def distinct(items):
    obj = dict(items)
    if len(obj) != len(items):
        raise ValueError("duplicate JSON key")
    return obj


def load_routes(path):
    if not path.is_file():
        raise ValueError("missing answer file")
    with path.open("rb") as stream:
        raw = stream.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("answer exceeds 64 KiB")
    doc = json.loads(raw.decode("utf-8"), object_pairs_hook=distinct)
    if type(doc) is not dict or set(doc) != {"routes"} or type(doc["routes"]) is not dict:
        raise ValueError("expected exactly one routes object")
    routes = doc["routes"]
    for key, entry in routes.items():
        if type(entry) is not dict or set(entry) != {"connected", "vias"}:
            raise ValueError("each route must contain exactly connected and vias")
        connected, vias = entry["connected"], entry["vias"]
        if type(connected) is not bool or type(vias) is not list:
            raise ValueError("expected a boolean and an array of centers")
        if not connected and vias:
            raise ValueError("a disconnected pair must have an empty via list")
        for point in vias:
            if type(point) is not list or len(point) != 2 or any(type(v) is not int for v in point):
                raise ValueError("a via center must be an integer [x, y] pair")
            if not (0 <= point[0] < WIDTH and 0 <= point[1] < HEIGHT):
                raise ValueError("via center is outside the image")
    return routes


def grade(gt, path):
    report = {"reward": 0, "total_pairs": len(gt)}
    try:
        pred = load_routes(path)
        if pred.keys() != gt.keys():
            raise ValueError("expected exactly the specified directed pairs")
    except (OSError, ValueError, RecursionError) as exc:
        report.update(valid=False, error=str(exc)[:200])
        return report

    details = {}
    for key, reference in gt.items():
        entry = pred[key]
        connected_ok = entry["connected"] == reference["connected"]
        expected, actual = reference["vias"], entry["vias"]
        squared = [(x - u) ** 2 + (y - v) ** 2 for (x, y), (u, v) in zip(actual, expected)]
        count_ok = len(expected) == len(actual)
        details[key] = {
            "connectivity_correct": connected_ok,
            "via_count_correct": count_ok,
            "ordered_errors_px": [round(d ** 0.5, 3) for d in squared],
            "correct": connected_ok and count_ok and all(d <= RADIUS ** 2 for d in squared),
        }
    report.update(
        valid=True,
        pairs=details,
        correct_decisions=sum(d["connectivity_correct"] for d in details.values()),
        correct_routes=sum(d["correct"] for d in details.values()),
        reward=int(all(d["correct"] for d in details.values())),
    )
    return report


def main():
    parser = argparse.ArgumentParser()
    for field in ("gt", "pred", "reward", "report"):
        parser.add_argument("--" + field, type=Path, required=True)
    args = parser.parse_args()
    report = grade(load_routes(args.gt), args.pred)
    args.report.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    args.reward.write_text(f"{report['reward']}\n", encoding="ascii")
    print(json.dumps(report))


if __name__ == "__main__":
    main()
