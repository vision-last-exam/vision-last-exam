"""Check an unordered, class-aware one-to-one inventory per camera frame."""
import argparse
import json
from pathlib import Path

from PIL import Image


def reject_duplicates(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate field")
    return obj


def maximum_matching(edges):
    """Assign each prediction to at most one eligible mask and vice versa."""
    owners = {}

    def assign(i, seen):
        for k in edges[i]:
            if k in seen:
                continue
            seen.add(k)
            if k not in owners or assign(owners[k], seen):
                owners[k] = i
                return True
        return False

    for i in range(len(edges)):
        assign(i, set())
    return len(owners)


def count_hits(mask_path, labels, rows, radius):
    edges = []
    with Image.open(mask_path) as image:
        pixels = image.load()
        w, h = image.size
        for row in rows:
            x, y = row["point"]
            ids = {pixels[i, j]
                   for j in range(max(0, y-radius), min(h, y+radius+1))
                   for i in range(max(0, x-radius), min(w, x+radius+1))
                   if (x-i)**2 + (y-j)**2 <= radius**2}
            edges.append([k for k in sorted(ids) if k and labels[k-1] == row["defect_type"]])
    return maximum_matching(edges)


def grade(pred, gt_path, truth):
    if not pred.is_file():
        return {"status": "missing_prediction", "reward": 0}
    try:
        with pred.open("rb") as stream:
            data = stream.read(65537)
        if len(data) > 65536:
            return {"status": "oversized_prediction", "reward": 0}
        obj = json.loads(data.decode("utf-8"), object_pairs_hook=reject_duplicates)
    except (OSError, ValueError, RecursionError):
        return {"status": "invalid_json", "reward": 0}
    frames = truth["frames"]
    if type(obj) is not dict or set(obj) != set(frames):
        return {"status": "invalid_ids", "reward": 0}
    matched = reported = perfect = 0
    for key, labels in frames.items():
        rows = obj[key]
        if type(rows) is not list:
            return {"status": "invalid_list", "reward": 0}
        for row in rows:
            if (type(row) is not dict or set(row) != {"defect_type", "point"}
                    or type(row["defect_type"]) is not str):
                return {"status": "invalid_fields", "reward": 0}
            point = row["point"]
            if (type(point) is not list or len(point) != 2 or
                    any(type(v) is not int or not 0 <= v < limit
                        for v, limit in zip(point, truth["size"]))):
                return {"status": "invalid_point", "reward": 0}
        path = gt_path.parent / "masks" / (key + ".png")
        hits = count_hits(path, labels, rows, truth["radius_px"]) if rows and labels else 0
        reported += len(rows)
        matched += hits
        perfect += int(len(rows) == hits == len(labels))
    expected = sum(map(len, frames.values()))
    return {"status": "scored", "matched": matched, "reported": reported,
            "expected": expected, "perfect_frames": perfect, "frames": len(frames),
            "instance_f1": 2*matched/(reported+expected),
            "reward": int(matched == reported == expected)}


def main():
    parser = argparse.ArgumentParser()
    for key in ("gt", "pred", "reward", "report"):
        parser.add_argument("--" + key, type=Path, required=True)
    args = parser.parse_args()
    report = grade(args.pred, args.gt, json.loads(args.gt.read_text()))
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.reward.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2) + "\n")
    args.reward.write_text(str(report["reward"]) + "\n")
    print(json.dumps(report))


if __name__ == "__main__":
    main()
