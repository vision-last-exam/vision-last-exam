"""Recreate the mark sampler and recover source IDs before reading the answer."""

import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import io
import json
from pathlib import Path
import zipfile

import numpy as np
from PIL import Image
from scipy.spatial.distance import cdist


TASK = Path(__file__).resolve().parents[1]
SHA256 = "f3d669da4b891d01fd679fc49b00ddbfb85cd0360ebe45060d1a923e16a54943"


def curves(record):
    for index, line in enumerate(record["splines"]):
        xy = np.column_stack((line["x"], line["y"]))
        if len(xy) < 4 or not np.isfinite(xy).all():
            continue
        arc = np.r_[0, np.cumsum(np.sqrt(np.sum(np.diff(xy, axis=0) ** 2, axis=1)))]
        grid = np.linspace(0, arc[-1], 121)
        yield index, np.column_stack([np.interp(grid, arc, col) for col in xy.T]), arc[-1]


def sample(record, frame, rng):
    lines = list(curves(record))
    for index, xy, length in lines:
        if not (19 <= length <= 40 and xy.min() >= 8 and xy.max() < 248):
            continue
        others = np.concatenate([q for j, q, _ in lines if j != index])
        if cdist(xy, others).min() > 2.5:
            continue
        marks = []
        for reverse, side in enumerate((xy, xy[::-1])):
            choices = []
            for k in range(10, 40):
                pt = np.rint(side[k]).astype(int)
                if cdist(pt[None], others).min() < 3.5 or cdist(pt[None], side[60:]).min() < 4:
                    continue
                x, y = pt
                if np.median(frame[y-5:y+6, x-5:x+6]) - frame[y, x] < 15:
                    continue
                if np.linalg.norm(pt - side[k]) <= .55:
                    choices.append((pt, 120 - k if reverse else k))
            if choices:
                marks.append(choices[rng.integers(len(choices))])
        if len(marks) == 2 and (np.linalg.norm(marks[0][0] - marks[1][0]) < 7 or rng.random() < .12):
            marks = [marks[rng.integers(2)]]
        for point, k in marks:
            yield tuple(point.tolist()), index, k


def pool(archive):
    with archive.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != SHA256:
            raise ValueError("Expected labeled_data.zip from Zenodo 8093305 v1.0")
    rng = np.random.default_rng(963)
    candidates = {}
    with zipfile.ZipFile(archive) as z:
        records = json.loads(z.read("labeled_data/labels.json"))
        # Earlier and excluded sections consume random draws too.
        for section, record in sorted(records.items()):
            if len(record["splines"]) < 10:
                continue
            png = z.read(f"labeled_data/frames/{section}/05.png")
            with Image.open(io.BytesIO(png)) as im:
                marks = list(sample(record, np.asarray(im, dtype=float), rng))
            owners = {idx for _, idx, _ in marks}
            if len(owners) >= 6 and len(marks) - len(owners) >= 2:
                candidates[section] = marks
    return candidates


def replay(archive):
    candidates = pool(archive)
    sections = json.loads((TASK / "authoring/sections.json").read_bytes())
    points = json.loads((TASK / "environment/assets/points.json").read_bytes())
    if sections.keys() != points.keys() or len(set(sections.values())) != len(points):
        raise ValueError("Expected one distinct source section per clip")
    rows, answer = [], {}
    for clip, marks in sorted(points.items()):
        section = sections[clip]
        samples = candidates[section]
        by_xy = {p: (idx, k) for p, idx, k in samples}
        if len(by_xy) != len(samples) or len(set(map(tuple, marks.values()))) != len(marks):
            raise ValueError(f"Ambiguous coordinate in {clip}")
        counts = Counter(idx for _, idx, _ in samples)
        groups = defaultdict(list)
        for key, (x, y) in sorted(marks.items()):
            idx, k = by_xy[x, y]
            groups[idx].append(key)
            rows.append((clip, key, section, idx, k, x, y))
        if any(len(group) != counts[idx] for idx, group in groups.items()):
            raise ValueError(f"Partial source group in {clip}")
        answer[clip] = dict(pairs=sorted(g for g in groups.values() if len(g) == 2),
                            singles=sorted(g[0] for g in groups.values() if len(g) == 1))
    return rows, answer


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("archive", type=Path)
    parser.add_argument("--output", type=Path, help="New directory for the reconstructed files")
    args = parser.parse_args()
    rows, answer = replay(args.archive)
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(["clip", "mark", "section", "spline_index", "sample_index", "x", "y"])
    writer.writerows(rows)
    if args.output:
        args.output.mkdir(parents=True, exist_ok=False)
        (args.output / "marks.csv").write_bytes(buf.getvalue().encode())
        (args.output / "answer.json").write_bytes((json.dumps(answer, indent=2) + "\n").encode())
    if answer != json.loads((TASK / "tests/gt.json").read_bytes()):
        raise SystemExit("Reconstructed partition differs from tests/gt.json")
    if buf.getvalue() != (TASK / "authoring/marks.csv").read_text(encoding="utf-8"):
        raise SystemExit("Reconstructed provenance differs from authoring/marks.csv")
    print(f"Verified {len(rows)} marks across {len(answer)} clips.")
