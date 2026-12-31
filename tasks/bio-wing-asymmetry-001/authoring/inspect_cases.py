"""Compare prior review cases with a fresh public survey. Run after audit.py."""

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

root = Path(__file__).resolve().parents[1]
assets = root / "environment/assets"
dest = Path(sys.argv[1])
book = json.loads((assets / "records.json").read_text())
points = np.asarray(json.loads((dest / "measurements.json").read_text()))
key = np.asarray(json.loads((root / "tests/gt.json").read_text())["pairs"])
# Wrong proposals from the two archived trials at 29f15dd. Display only.
earlier = {23: [91, 102], 29: [42, 130], 75: [66, 98], 76: [118, 140], 77: [23, 80]}
z = points[..., 0] + 1j * points[..., 1]
reg = (z - z[:, 1:2]) * 480 / (z[:, 9:10] - z[:, 1:2])
font = ImageFont.load_default(size=18)
title = ImageFont.load_default(size=23)
ink = "#153c42"


def compare(index, proposal):
    original = key[index - 1]
    view = np.vstack((original, proposal)) - 1
    midpoint = reg[view].mean(1)
    xy = np.stack((midpoint.real, midpoint.imag), axis=-1)
    target = np.asarray(book["midpoints"][index - 1])
    errors = xy - target
    loss = np.log1p((errors / 4) ** 2).sum(-1)
    # Show the landmark contributing the largest midpoint advantage.
    k = int(np.argmax(loss[1] - loss[0]))
    print(
        "Record",
        index,
        "landmark",
        k + 1,
        "filed",
        target[k],
        "estimates",
        xy[:, k].round(2).tolist(),
        "total midpoint costs",
        loss.sum(1).round(2),
    )
    surface = Image.new("RGB", (1112, 962), "#f3f6f4")
    d = ImageDraw.Draw(surface)
    d.text(
        (18, 12),
        f"Record {index}     /     Original camera crops at 2x",
        font=title,
        fill=ink,
    )
    for h, label in enumerate(
        ["2   dark patch", "10   basal branch", f"{k + 1}   midpoint comparison"]
    ):
        d.text((168 + 312 * h, 55), label, font=font, fill=ink)
    marks = []
    for j, num in enumerate(view.ravel()):
        y = 86 + 184 * j
        d.text((18, y + 56), f"w{num + 1:03d}", font=title, fill=ink)
        with Image.open(assets / f"w{num + 1:03d}.jpg") as im:
            for h, site in enumerate([1, 9, k]):
                a, b = points[num, site]
                x = 168 + 312 * h
                u, v = round(a / 40) * 40 - 74, round(b / 40) * 40 - 44
                patch = im.crop((u, v, u + 148, v + 88))
                surface.paste(
                    patch.resize((296, 176), Image.Resampling.NEAREST), (x, y)
                )
                marks.append(
                    (x + round(2 * (a - u) + 0.5), y + round(2 * (b - v) + 0.5))
                )
    surface.save(dest / f"case-{index}-plain.png")
    for x, y in marks:
        box = x - 11, y - 11, x + 11, y + 11
        d.ellipse(box, outline=ink, width=4)
        d.ellipse(box, outline="#ffd165", width=2)
    for j in range(4):
        d.text(
            (18, 176 + 184 * j),
            "Source pair" if j < 2 else "Old proposal",
            font=font,
            fill=ink,
        )
    d.text(
        (18, 829),
        f"Registered midpoint at landmark {k + 1}     /     Filed ({target[k, 0]}, {target[k, 1]})     /     Grid spacing 12 px",
        font=title,
        fill=ink,
    )
    for h, label in enumerate(["Source pair", "Old proposal"]):
        a, b = xy[h, k]
        d.text(
            (18, 871 + 33 * h),
            f"{label}     ({a:.2f}, {b:.2f})       Total midpoint cost across 11 sites   {loss[h].sum():.2f}",
            font=font,
            fill=ink,
        )
    surface.save(dest / f"case-{index}-marked.png")


for index, proposal in earlier.items():
    compare(index, proposal)
