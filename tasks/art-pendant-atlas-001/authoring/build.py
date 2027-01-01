"""Rebuild from the BODY-POLITICS release, SMO2, SMO3, SMO4 and SMO5a."""

import csv
import json
import random
import re
from xml.etree import ElementTree as ET
from pathlib import Path
import io, zipfile, sys, os
from PIL import Image, ImageDraw
import numpy as np


def read(z, f, w=820):
    """Diffuse reconstruction under frontal illumination using order-one HSH."""
    with z.open(f) as p:
        assert p.readline().strip() == b"#HSH1.2" and p.readline().strip() == b"3"
        width, height, c = map(int, p.readline().split())
        assert p.readline().strip() == b"4 2 1"
        scales, offsets = np.frombuffer(p.read(32), dtype="<f4").reshape(2, 4)
        x = np.frombuffer(p.read(), dtype=np.uint8).reshape(height, width, c, 4)
        # H0 and H2 at cos(theta)=1. H1,H3 vanish.
        b = (x[:, :, :, 0] * scales[0] + 255 * offsets[0]) / np.sqrt(2 * np.pi) + (
            x[:, :, :, 2] * scales[2] + 255 * offsets[2]
        ) * np.sqrt(3 / (2 * np.pi))
        a = Image.fromarray(np.rint(b).clip(0, 255).astype("uint8"))
        a.thumbnail((w, w), Image.Resampling.LANCZOS)
        return a


def load(d, label):
    return zipfile.ZipFile(next(d.glob("SMO" + label + "*")))


def build(d, out):
    assets = out / "assets"
    assets.mkdir(exist_ok=False, parents=True)
    key = ET.fromstring(load(d, "5a").read("word/document.xml"))
    references = []
    for p in key.findall(".//{*}p"):
        x = "".join(p.itertext())
        tag = re.search(r"O(\d+)_microwear_(\d+)", x.replace(" ", ""))
        if tag and int(tag[1]) != 3:
            references.append(tuple(map(int, tag.groups())))
    assert len(references) == 23
    objects = sorted({i for i, j in references})
    rng = random.Random(219361)
    rng.shuffle(objects)
    rng.shuffle(references)
    fields = load(d, "2")
    sources = []
    for slot, (ob, k) in enumerate(references, 1):
        (f,) = [
            n for n in fields.namelist() if re.fullmatch(f"O{ob}[-_]microwear_{k}.*", n)
        ]
        raw = Image.open(io.BytesIO(fields.read(f))).convert("RGB")
        raw.thumbnail((920, 650), Image.Resampling.LANCZOS)
        raw.info.clear()
        raw.save(assets / f"field{slot:02}.webp", quality=94)
        sources.append(f)
    doc = load(d, "4")
    rti = load(d, "3")
    photos = [
        [],
        [2],
        [3, 4],
        [],
        [6],
        [7, 8],
        [9, 10],
        [11, 12],
        [14, 13],
        [15, 16],
        [17, 18],
    ]
    material = [
        "",
        "gilded silver",
        "gilded silver",
        "",
        "silver",
        "silver",
        "silver",
        "gilded silver",
        "silver",
        "silver",
        "gilt bronze",
    ]
    height = [0, 32, 37, 0, 29, 26, 26, 34.07, 27.50, 34, 30]
    # Label rectangles expressed in original pixel coordinates.
    labels = {
        4: (154, 384, 337, 449),
        13: (110, 416, 234, 588),
        16: (180, 310, 250, 435),
        18: (264, 255, 445, 407),
    }
    rows = []
    for j, i in enumerate(objects):
        token = chr(65 + j)
        rows.append([token, material[i], height[i], sum(a == i for a, b in references)])
        for k, n in enumerate(photos[i], 1):
            (f,) = [x for x in doc.namelist() if x.startswith(f"word/media/image{n}.")]
            im = Image.open(io.BytesIO(doc.read(f))).convert("RGBA")
            clean = Image.new("RGB", im.size, "white")
            clean.paste(im, mask=im.getchannel("A"))
            if n in labels:
                ImageDraw.Draw(clean).rectangle(labels[n], fill=(186, 186, 186))
            clean.save(assets / f"{token}{k}.png")
        if i == 1:
            for num in [2, 3]:
                im = read(rti, f"RTI models/O1.{num}.rti", 1100)
                im.save(assets / f"{token}{num}.webp", quality=97)
    with (assets / "inventory.csv").open("w") as f:
        w = csv.writer(f)
        w.writerow(["object", "material", "approximate_height_mm", "fields"])
        w.writerows(rows)
    mapping = {chr(65 + j): i for j, i in enumerate(objects)}
    (out / "source_order.json").write_text(
        json.dumps({"objects": mapping, "fields": sources}, indent=1) + "\n"
    )
    (out / "gt.json").write_text(
        json.dumps(
            {"objects": "".join(chr(65 + objects.index(i)) for i, j in references)}
        )
        + "\n"
    )


if __name__ == "__main__":
    build(*map(Path, sys.argv[1:3]))
