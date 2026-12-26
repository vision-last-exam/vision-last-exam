"""Regenerate the release from the publisher's original ZIP members."""
import argparse
from collections import Counter
import hashlib
import io
import json
from pathlib import Path
from zipfile import ZipFile

import cv2 as cv
import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
# Semantic Map Specification.txt and Bouding_Boxes.zip use different names.
PALETTE = {"00FF00": "live_knot", "FF0000": "dead_knot", "FF6400": "missing_knot",
           "FFAF00": "cracked_knot", "FF0064": "crack", "FF00FF": "resin"}
BOX_NAMES = {"Live_Knot": "live_knot", "Dead_Knot": "dead_knot",
             "Knot_missing": "missing_knot", "knot_with_crack": "cracked_knot",
             "Crack": "crack", "resin": "resin"}
WIDTH = 2304
HEIGHT = 1024


def load_member(raw, expected):
    if hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError("Source member hash mismatch")
    image = Image.open(io.BytesIO(raw))
    assert image.size == (2800, HEIGHT) and image.mode == "RGB"
    return image


def validate_boxes(raw, left, kinds, indexed):
    # Check that each retained component has a unique object box of its class.
    boxes = []
    for line in raw.decode().splitlines():
        if not line.strip():
            continue
        tag, *coords = line.replace(",", ".").split()
        a, b, c, d = [round(float(v)*scale) for v, scale in zip(coords, (2800, HEIGHT, 2800, HEIGHT))]
        if c <= left or a >= left + WIDTH:
            continue
        assert left <= a < c <= left+WIDTH
        boxes.append((BOX_NAMES[tag], a-left, b, c-left, d))
    assert Counter(x[0] for x in boxes) == Counter(kinds)
    for i, label in enumerate(kinds, 1):
        y, x = np.where(indexed == i)
        candidates = [box for box in boxes if box[0] == label and
                      max(abs(v-w) for v, w in zip(box[1:], (x.min(), y.min(), x.max()+1, y.max()+1))) <= 4]
        assert len(candidates) == 1, (label, boxes, (x.min(), y.min(), x.max()+1, y.max()+1))
        boxes.remove(candidates[0])


def instances(labels, left):
    source = np.asarray(labels)
    indexed = np.zeros((HEIGHT, WIDTH), dtype=np.uint8)
    kinds = []
    for _, rgb in sorted(labels.getcolors(), key=lambda pair: pair[1]):
        if rgb == (0, 0, 0):
            continue
        label = PALETTE[bytes(rgb).hex().upper()]
        count, components, stats, _ = cv.connectedComponentsWithStats(cv.inRange(source, rgb, rgb))
        for i in range(1, count):
            x, _, width, _, _ = stats[i]
            if x+width <= left or x >= left+WIDTH:
                continue
            assert left <= x and x+width <= left+WIDTH  # Never truncate an object.
            kinds.append(label)
            indexed[components[:, left:left+WIDTH] == i] = len(kinds)
    assert np.array_equal(indexed != 0, source[:, left:left+WIDTH].any(axis=2))
    return kinds, indexed


def build(rows, read, destination):
    images = destination / "environment/assets/boards"
    tests = destination / "tests"
    masks = tests / "masks"
    for d in (images, masks):
        d.mkdir(parents=True, exist_ok=True)
        if any(d.iterdir()):
            raise ValueError(f"Expected an empty output directory: {d}")

    frames = {}
    for key, row in rows.items():
        source, left = row["source"], row["left"]
        assert 0 <= left <= 2800 - WIDTH
        photo = load_member(read("Images1", f"Images1/{source}.bmp"), row["photo_sha256"])
        labels = load_member(read("Semantic Maps", f"Semantic Maps/{source}_segm.bmp"),
                             row["labels_sha256"])
        kinds, indexed = instances(labels, left)
        validate_boxes(read("Bouding_Boxes", f"Bouding Boxes/{source}_anno.txt"), left, kinds, indexed)
        # Keep the original classes through component extraction and box validation.
        # Only the scoring taxonomy merges the two intact branch grades.
        frames[key] = ["intact_knot" if k in {"live_knot", "dead_knot"} else k for k in kinds]
        Image.fromarray(indexed).save(masks / f"{key}.png", optimize=True)
        photo.crop((left, 0, left+WIDTH, HEIGHT)).save(
            images / f"{key}.jpg", quality=91, subsampling=0, optimize=True)
    gt = dict(size=[WIDTH, HEIGHT], radius_px=16, frames=frames)
    (tests / "gt.json").write_text(json.dumps(gt, indent=2) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="directory with the ZIPs listed in PROVENANCE.md")
    parser.add_argument("destination", type=Path, help="new output directory")
    args = parser.parse_args()
    rows = json.loads((HERE / "fields.json").read_text())
    with (ZipFile(args.source / "Images1.zip") as images,
          ZipFile(args.source / "Semantic Maps.zip") as masks,
          ZipFile(args.source / "Bouding_Boxes.zip") as boxes):
        sources = {"Images1": images, "Semantic Maps": masks, "Bouding_Boxes": boxes}
        build(rows, lambda archive, member: sources[archive].read(member), args.destination)


if __name__ == "__main__":
    main()
