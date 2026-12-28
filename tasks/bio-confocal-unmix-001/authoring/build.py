"""Rebuild public projections and private full-record measurements separately."""

import argparse
import hashlib
import itertools
import json
import random
import urllib.request
from pathlib import Path

import numpy as np
from PIL import Image, ImageSequence


URL = ("https://gitlab.com/scikit-image/data/-/raw/"
       "2cdc5ce89b334d28f06a58c9f0ca21aa6992a5ba/kidney-tissue-fluorescence.tif")
SHA = "80c0799bc58b08cf6eaa53ecd202305eb42fd7bc73746cb6c5064dbeae7e8476"
SITES = [
    (205, 149), (223, 306), (431, 266), (209, 251), (279, 74), (151, 234),
    (82, 158), (404, 331), (436, 361), (213, 350), (218, 191), (322, 437),
    (242, 227), (307, 407), (405, 155), (426, 343), (411, 91), (329, 206),
    (245, 260), (323, 355), (288, 112), (334, 254), (106, 91), (139, 393),
]
SHEARS = [
    [(-1, 2), (-2, -2), (-1, -1), (0, -1)],
    [(1, -2), (0, 1), (0, 2), (-1, 0)],
    [(2, -2), (2, 0), (0, -2), (2, -1)],
    [(1, 0), (1, -1), (2, 2), (-2, 0)],
    [(-1, -2), (-1, 1), (-2, 2), (2, 1)],
    [(1, 1), (1, 2), (-2, 1), (-2, -1)],
]


def stack(cache):
    cache.mkdir(parents=True, exist_ok=True)
    path = cache / "kidney.tif"
    if not path.exists():
        with urllib.request.urlopen(URL, timeout=90) as stream:
            data = stream.read()
        if hashlib.sha256(data).hexdigest() != SHA:
            raise ValueError("unrecognized download")
        path.write_bytes(data)
    if hashlib.sha256(path.read_bytes()).hexdigest() != SHA:
        raise ValueError("wrong raw TIFF")
    with Image.open(path) as image:
        assert image.n_frames == 48 and image.size == (512, 512)
        planes = np.stack([np.array(page, dtype=np.int32) for page in ImageSequence.Iterator(image)])
    assert planes.min() >= 0 and planes.max() <= 4095
    return planes.reshape(16, 3, 512, 512)


def measure(volume, sites):
    truth = {}
    for key, (x, y) in sites.items():
        spectra = volume[:, :, y, x]
        total = spectra.sum(axis=1)
        z = int(total.argmax())
        assert np.count_nonzero(total == total[z]) == 1
        truth[key] = [z, *spectra[z].tolist()]
    return truth


def project(volume, weights, dx, dy):
    result = np.zeros((512, 512), dtype=np.int32)
    for z, plane in enumerate(volume):
        a, b = dx * (z - 7), dy * (z - 7)
        mixed = sum(w * channel for w, channel in zip(weights, plane))
        x0, x1 = max(0, -a), min(512, 512 - a)
        y0, y1 = max(0, -b), min(512, 512 - b)
        target = result[y0 + b:y1 + b, x0 + a:x1 + a]
        np.maximum(target, mixed[y0:y1, x0:x1], out=target)
    return (16 * (result // 8)).astype(np.uint16)


def write_json(path, data):
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--cache", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    volume = stack(args.cache)
    assets = args.out / "environment/assets"
    assets.mkdir(parents=True, exist_ok=False)
    (args.out / "tests").mkdir(exist_ok=True)
    rng = random.Random(1944722412599820911)
    locations = SITES.copy()
    rng.shuffle(locations)
    sites = {f"P{i:02}": xy for i, xy in enumerate(locations, 1)}
    write_json(args.out / "tests/gt.json", measure(volume, sites))
    views = [(w, v) for w, group in zip(itertools.permutations((4, 2, 1)), SHEARS) for v in group]
    rng.shuffle(views)
    manifest = {}
    for i, (weights, (dx, dy)) in enumerate(views, 1):
        name = f"view_{i:02}.png"
        manifest[name] = {"weights": weights, "shear": [dx, dy]}
        Image.fromarray(project(volume, weights, dx, dy)).save(assets / name)
    write_json(assets / "scan.json", {"views": manifest, "sites": sites})


if __name__ == "__main__":
    main()
