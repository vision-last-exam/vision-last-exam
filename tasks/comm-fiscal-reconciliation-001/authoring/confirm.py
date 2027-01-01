"""Recheck the money identities with separately grouped pound values and
test the source of the two JPEGs against the original digital folio pair."""

import io
import json
from pathlib import Path
import sys
import zipfile
from PIL import Image
import numpy as np

task = Path(__file__).resolve().parents[1]
gold = json.loads((task / "tests/gt.json").read_text())
with zipfile.ZipFile(Path(sys.argv[1]) / "images.zip") as z:
    for side, file in [("r", "recto"), ("v", "verso")]:
        (n,) = [
            f
            for f in z.namelist()
            if f.startswith("images/") and f.endswith("_202" + side + ".jpg")
        ]
        raw = np.asarray(Image.open(io.BytesIO(z.read(n))).convert("L"), float)
        enc = np.asarray(
            Image.open(task / f"environment/assets/{file}.jpg").convert("L"), float
        )
        print(
            side, "mean absolute grayscale difference", round(abs(raw - enc).mean(), 3)
        )
        assert raw.shape == enc.shape == (3439, 2235) and abs(raw - enc).mean() < 2


# Recast the account in exact pounds and gold counts. This check uses no
# parsing rules from build.py. For the faded top line derive the consolidated
# Rhenish receipt independently from the outlay and stated remnant.
from fractions import Fraction as F


def pennies(p):
    assert (240 * p).denominator == 1
    return int(240 * p)


i = 311504 + F(5, 8) + F(18, 240)
first = 5312 + F(3, 8) + F(8, 240)
second = 148633 + F(5, 8) + F(28, 240)
paid = 278227 + F(72, 240)
claim = 45402 + F(5, 8) + F(28, 240)
settlement = 12125 + F(82, 240)
left = i - paid
assert claim - settlement == left == 33277 + F(2, 5)
rhenish = 250 - 86
assert rhenish == 164
assert gold["income"] == [
    pennies(i - first - second),
    19782 - (1045 + 39825),
    rhenish - 4,
]
assert gold["debt"] == [pennies(33277 - left), 19782 - (143874 - 73092), 86 - 250 + 164]
converted = F(73092 * 41, 48) + F(86 * 5, 8)
assert gold["conversion"] == pennies(claim - converted)
assert gold["closing"] == pennies(settlement + 33277 - claim)
print("All eight residuals recast in pounds or coins", gold)
# Check text from geometry rather than the stored PAGE order.
import xml.etree.ElementTree as ET

source = json.loads((task / "authoring/source_rows.json").read_text())
assert len(source) == 18
with zipfile.ZipFile(Path(sys.argv[1]) / "transcriptions.zip") as z:
    for side in ("r", "v"):
        (file,) = [f for f in z.namelist() if f.endswith("_202" + side + ".xml")]
        page = ET.fromstring(z.read(file))
        geom = []
        for node in page.findall(".//{*}TextLine"):
            pts = [
                tuple(map(int, t.split(",")))
                for t in node.find("{*}Coords").attrib["points"].split()
            ]
            y = sum(y for x, y in pts) / len(pts)
            geom.append((y, node.findtext("{*}TextEquiv/{*}Unicode") or ""))
        for label, (s, i, j, box, expr) in source.items():
            if s != side:
                continue
            excerpt = " ".join(
                " ".join(t.split()) for y, t in sorted(geom) if box[1] <= y < box[3]
            )
            assert expr in excerpt, (label, excerpt, expr)
            assert "#" not in expr
            print(label, expr)
