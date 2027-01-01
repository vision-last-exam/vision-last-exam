"""Blind field record based on all capture sessions in the release."""

import csv
import json
import random
import sys
import zipfile
from pathlib import Path
from collections import defaultdict
from PIL import Image, ImageOps


def mask_for(r, t):
    # Decode the column-major alternating run lengths from the published CSV.
    import numpy as np

    head, code = r["segmentation_mask_rle"].split(":", 1)
    h, w = map(int, head.split("x"))
    assert t.size == (w, h)
    runs = []
    cursor = 0
    while cursor < len(code):
        value = 0
        shift = 0
        while True:
            v = ord(code[cursor]) - 48
            cursor += 1
            value |= (v & 31) << shift
            shift += 5
            if not v & 32:
                break
        if v & 16:
            value -= 1 << shift
        if len(runs) >= 3:
            value += runs[-2]
        runs.append(value)
    assert sum(runs) == w * h and min(runs) >= 0
    pixels = np.repeat((np.arange(len(runs)) % 2).astype("uint8"), runs).reshape(
        h, w, order="F"
    )
    return Image.fromarray(pixels * 255)


def build(source, folder):
    photo = zipfile.ZipFile(source / "Raw_Data.zip")
    index = defaultdict(list)
    with (source / "metadata.csv").open() as f:
        for row in csv.DictReader(f):
            index[int(row["identity"])].append(row)
    order = sorted(index)
    random.Random(809715).shuffle(order)
    assert len(order) == 207
    a = folder / "assets"
    a.mkdir(parents=True, exist_ok=False)
    groups = defaultdict(list)
    records = []
    with (a / "surveys.csv").open("w") as f:
        print("encounter,survey,photo_count", file=f)
        for j, m in enumerate(order, 1):
            rows = sorted(index[m], key=lambda r: r["file_name"])
            usable = [r for r in rows if r["segmentation_mask_rle"]]
            assert len(usable) >= 2
            c = {int(t["recapture_id"]) for t in rows}
            s = {int(t["survey"]) for t in rows}
            assert len(c) == len(s) == 1
            counter = c.pop()
            groups[counter].append(j)
            number = s.pop()
            print(f"{j},{number},{len(rows)}", file=f)
            # The endpoint photographs represent the encounter, no use of labels or image scores.
            names = []
            for r, side in zip((usable[0], usable[-1]), "ab"):
                n = f"Raw_Data/{m}/" + r["file_name"]
                with Image.open(photo.open(n)) as im:
                    t = ImageOps.exif_transpose(im).convert("RGB")
                    mask = mask_for(r, t)
                    box = mask.getbbox()
                    assert box is not None
                    t = Image.composite(
                        t, Image.new("RGB", t.size, (116, 116, 116)), mask
                    ).crop(box)
                    t.thumbnail((440, 440), Image.Resampling.LANCZOS)
                    t.save(
                        a / f"E{j:03}{side}.webp", format="WEBP", quality=78, method=3
                    )
                names.append(n)
            records.append([m, number, counter, names])
    (folder / "captures.json").write_text(json.dumps(records, indent=1) + "\n")
    answer = sorted(q for q in groups.values() if len(q) > 1)
    hist = sorted(sorted(records[i - 1][1] for i in q) for q in answer)
    counts = [sum(j in h for h in hist) for j in range(1, 9)]
    assert all(len(h) == len(set(h)) for h in hist)
    images = sum(len(index[records[j - 1][0]]) for a in answer for j in a)
    assert images == 116
    (folder / "register.json").write_text(
        json.dumps({"histories": hist, "margins": counts, "images": images}) + "\n"
    )
    (folder / "gt.json").write_text(json.dumps({"groups": answer}) + "\n")
    print(
        len(groups),
        answer,
        counts,
        sum(p.stat().st_size for p in a.iterdir()),
        flush=True,
    )


if __name__ == "__main__":
    build(*map(Path, sys.argv[1:]))
