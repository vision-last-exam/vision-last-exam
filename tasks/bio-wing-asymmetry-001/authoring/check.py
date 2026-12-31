"""Independently verify specimen links, axes and the separation in record space."""

import csv
import hashlib
import json
import sys
import zipfile
from pathlib import Path

import numpy as np
from PIL import Image

root = Path(__file__).resolve().parents[1]
images = root / "environment/assets"
book = json.loads((images / "records.json").read_text())
files = json.loads((root / "authoring/sources.json").read_text())
truth = json.loads((root / "tests/gt.json").read_text())["pairs"]
raw = Path(sys.argv[1])
with (raw / "Lasius-niger-wings.csv").open() as f:
    reader = csv.reader(f)
    next(reader)
    pts = {key: np.array(vals, float).reshape(13, 2) for key, *vals in reader}


def project(p):
    axis = p[9] - p[1]
    matrix = np.array([[axis[0], axis[1]], [axis[1], -axis[0]]]) / np.dot(axis, axis)
    return (p - p[1]) @ matrix * 480


def specimen(f):
    return f.split("-L.")[0].split("-R.")[0]


pool = np.stack([project(pts[f]) for f in files["pool"]])
assert len(files["pool"]) == len(set(files["pool"])) == 180
assert not set(files["pool"]) & set(files["calibration"])
cohort = {
    specimen(f)
    for f in pts
    if "-M-" in f
    and 2 <= int(f[8:11]) <= 6
    and specimen(f) + "-L.dw.png" in pts
    and specimen(f) + "-R.dw.png" in pts
}
assert {specimen(f) for f in files["pool"]} == cohort
for (i, j), rec, midpoints in zip(
    truth, book["differences"], book["midpoints"], strict=True
):
    mean = (pool[i - 1] + pool[j - 1]) / 2
    assert np.array_equal(12 * np.rint(mean / 12), midpoints)
    a, b = files["pool"][i - 1], files["pool"][j - 1]
    assert (
        a.endswith("-L.dw.png")
        and b.endswith("-R.dw.png")
        and specimen(a) == specimen(b)
    )
    raw_delta = pool[i - 1] - pool[j - 1]
    assert np.array_equal(np.hypot(raw_delta[:, 0], raw_delta[:, 1]).round(), rec)


def locate(source, name):
    with source.open(name) as entry, Image.open(entry) as photo:
        p = pts[name].copy()
        p[:, 1] = photo.height - p[:, 1]
    middle = p[[1, 9]].mean(axis=0)
    return (p - np.round(middle, -2)) * 0.5 + [849.75, 379.75]


with zipfile.ZipFile(raw / "Lasius-niger-wings.zip") as source:
    for k, ref in zip(files["calibration"], book["calibration"], strict=True):
        assert np.array_equal(locate(source, k), ref)
    pixels = np.stack([locate(source, k) for k in files["pool"]])
    if len(sys.argv) > 2:
        Path(sys.argv[2]).write_text(json.dumps(pixels.tolist()) + "\n")
assert (
    len({hashlib.sha256(f.read_bytes()).digest() for f in images.glob("*.jpg")}) == 208
)
distances = []
diff = pool[:, None] - pool[None, :]
diff = np.linalg.norm(diff, axis=-1)
for c in book["differences"]:
    d = ((diff - c) ** 2).sum(axis=2)
    d[np.tril_indices(len(pool))] = np.inf
    i, j = truth[len(distances)]
    assert np.unravel_index(d.argmin(), d.shape) == tuple(sorted((i - 1, j - 1)))
    distances.append(np.sqrt(np.partition(d.ravel(), 1)[:2]))
print("Largest source residual", max(a for a, b in distances))
print("Closest wrong pair", min(b for a, b in distances))
