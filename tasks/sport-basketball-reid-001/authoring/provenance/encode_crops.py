"""Re-encode the detached player crops in a fresh copy of the archive."""

import base64
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

folder = Path(sys.argv[1]) / "environment/assets"
path = folder / "proposals.json"
data = json.loads(path.read_bytes())
task = Path(sys.argv[1])
key = task / "tests/gt.json"
gt = json.loads(key.read_bytes())
import random

kernel_rng = random.Random(732)
rng = random.Random(20261227)
phase_rng = random.Random(5488)


def export(image, entry, dst):
    entry["kernel_y"] = kernel_rng.choice(["bilinear", "bicubic", "lanczos"])
    gray = image.convert("L").convert("F")
    for x0, y0, x1, y1 in gt["redactions"][dst.name]:
        if entry.get("mirrored"):
            x0, x1 = gray.width - x1, gray.width - x0
        gray.paste(80.0, (x0, y0, x1, y1))
    entry["phase_x"] = phase_rng.randrange(5)
    entry["phase_y"] = phase_rng.randrange(5)
    x = entry["phase_x"] / 8
    y = entry["phase_y"] / 8
    # Preserve unmirrored native luminance for the overlap reconstruction test.
    if entry.get("mirrored") is not None:
        native = np.asarray(gray, np.uint8)
        if entry["mirrored"]:
            native = native[:, ::-1]
        gt.setdefault("radiance", {})[dst.stem] = base64.b64encode(
            native.tobytes()
        ).decode("ascii")
    horizontal = gray.resize(
        (79, image.height),
        Image.Resampling[entry["kernel_x"].upper()],
        box=(x, 0, image.width - 0.5 + x, image.height),
    )
    resized = horizontal.resize(
        (79, 97),
        Image.Resampling[entry["kernel_y"].upper()],
        box=(0, y, 79, image.height - 0.5 + y),
    )
    pixels = np.rint(30 + np.asarray(resized) * 0.75).clip(0, 255).astype(np.uint8)
    Image.fromarray(pixels).save(dst, quality=94)


for item in data["unplaced"]:
    src = folder / item["crop"]
    assert src.suffix == ".png" and src.parent == folder
    dst = src.with_suffix(".jpg")
    with Image.open(src) as image:
        mirrored = rng.randrange(2)
        if mirrored:
            image = image.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
        entry = gt["overlaps"][item["label"]]
        entry["kernel_x"] = kernel_rng.choice(["bilinear", "bicubic", "lanczos"])
        entry["mirrored"] = mirrored
        entry["width"], entry["height"] = image.size
        export(image, entry, dst)
    item["crop"] = dst.name
    src.unlink()
gt["positioned_sizes"] = {}
for frame in (data["anchors"] | data["snapshots"]).values():
    for item in frame["proposals"]:
        src = folder / item["crop"]
        dst = src.with_suffix(".jpg")
        with Image.open(src) as image:
            entry = dict(
                width=image.width,
                height=image.height,
                kernel_x=kernel_rng.choice(["bilinear", "bicubic", "lanczos"]),
            )
            gt["positioned_sizes"][dst.name] = entry
            export(image, entry, dst)
        item["crop"] = dst.name
        src.unlink()
key.write_bytes((json.dumps(gt, indent=2) + "\n").encode())
path.write_bytes((json.dumps(data, indent=2) + "\n").encode())
