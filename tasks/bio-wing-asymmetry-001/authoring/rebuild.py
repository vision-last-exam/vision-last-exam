"""Recover the source sample and regenerate all photographs, records and labels."""

import csv
import hashlib
import json
import random
import sys
import zipfile
from pathlib import Path

import cv2
import numpy as np

cv2.setNumThreads(1)


def normalized(p):
    z = p[:, 0] - 1j * p[:, 1]
    z = (z - z[1]) / (z[9] - z[1]) * 480
    return np.stack([z.real, z.imag], axis=1)


def render(im, points, file):
    # The CSV uses an ordinate measured upwards from the bottom edge.
    p = points.copy()
    p[:, 1] = im.shape[0] - p[:, 1]
    # Preserve the acquisition angle and scale. The centre of the two
    # anchors is rounded to the nearest 100 native pixels for framing.
    mid = np.rint((p[1] + p[9]) / 200) * 100
    origin = (mid - [1700, 760]).astype(int)
    w, h = 1344, 864
    locations = (p - origin - 0.5) / 2
    assert np.all(locations > 14) and np.all(locations < [w - 14, h - 14])
    field = np.full((2 * h, 2 * w), 255, np.uint8)
    x, y = origin
    u, v = max(0, x), max(0, y)
    r, b = min(x + 2 * w, im.shape[1]), min(y + 2 * h, im.shape[0])
    field[v - y : b - y, u - x : r - x] = im[v:b, u:r]
    small = cv2.resize(field, (w, h), interpolation=cv2.INTER_AREA)
    assert cv2.imwrite(
        str(file), small, [cv2.IMWRITE_JPEG_QUALITY, 90, cv2.IMWRITE_JPEG_OPTIMIZE, 1]
    )
    return locations


def write(path, data):
    path.write_text(json.dumps(data, indent=1) + "\n")


def record(a, b):
    first = normalized(a)
    second = normalized(b)
    distances = np.rint(np.linalg.norm(first - second, axis=1))
    midpoints = 12 * np.rint((first + second) / 24)
    return distances.astype(int).tolist(), midpoints.astype(int).tolist()


def build(source, out):
    coord = source / "Lasius-niger-wings.csv"
    archive = source / "Lasius-niger-wings.zip"
    if (
        hashlib.sha256(coord.read_bytes()).hexdigest()
        != "fa57c6145026ee4ed480c14a16a2f45f255edab59b15fbb735539288c2a36b77"
    ):
        raise ValueError("Check the coordinate file")
    pts = {
        a[0]: np.array(a[1:], float).reshape(-1, 2)
        for a in list(csv.reader(coord.open()))[1:]
    }
    specimens = {}
    for s in sorted(pts):
        if "-M-" not in s or not s.endswith("-L.dw.png"):
            continue
        other = s.replace("-L.", "-R.")
        if other in pts:
            specimens[s[:-9]] = (s, other)
    refs = [s for key, pair in specimens.items() if int(key[8:11]) == 1 for s in pair]
    test = [pair for key, pair in specimens.items() if 2 <= int(key[8:11]) <= 6]
    assert len(refs) == 28 and len(test) == 90
    pool = [s for pair in test for s in pair]
    random.Random(619723031).shuffle(pool)
    random.Random(414719667).shuffle(test)
    random.Random(220969791).shuffle(refs)
    path = out / "environment/assets"
    for d in [path, out / "tests", out / "authoring"]:
        d.mkdir(parents=True, exist_ok=True)

    locations = {}

    def plot(read):
        for prefix, order in [("ref", refs), ("w", pool)]:
            for i, key in enumerate(order, 1):
                im = cv2.imdecode(
                    np.frombuffer(read(key), np.uint8), cv2.IMREAD_GRAYSCALE
                )
                locations[key] = render(im, pts[key], path / f"{prefix}{i:03d}.jpg")

    with archive.open("rb") as f:
        if (
            hashlib.file_digest(f, "md5").hexdigest()
            != "befc97c96e34113e3a167a8534dba71e"
        ):
            raise ValueError("Check the image archive")
    with zipfile.ZipFile(archive) as z:
        plot(z.read)
    examples = [locations[s].tolist() for s in refs]
    records = [record(pts[left], pts[right]) for left, right in test]
    distances, midpoints = zip(*records)
    write(
        path / "records.json",
        {"calibration": examples, "differences": distances, "midpoints": midpoints},
    )
    write(
        out / "authoring/sources.json",
        {"calibration": refs, "pool": pool, "pairs": test},
    )
    write(
        out / "tests/gt.json",
        {"pairs": [[pool.index(l) + 1, pool.index(r) + 1] for l, r in test]},
    )


if __name__ == "__main__":
    build(*map(Path, sys.argv[1:]))
