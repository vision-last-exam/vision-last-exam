"""Rebuild the roll and the filing cards from e-NDP. No model output is used."""

from pathlib import Path
from PIL import Image
from xml.etree.ElementTree import parse
import sys, json, hashlib, re

# Each span is inclusive. Keep the continuous narrative introducing the scrutineers together.
spans = {
    13: [(6, 22)]
    + [(x, x + 1) for x in (23, 25, 27, 29)]
    + [(31, 33), (34, 35), (36, 37)],
    14: [(x, x + 1) for x in range(3, 38, 2)],
    15: [(x, x + 1) for x in range(2, 30, 2)] + [(30, 35)],
}


def scan(root, num):
    p = next(root.rglob(f"{num:04d}_[LR]*.xml"))
    return Jpeg(root, p), parse(p).findall(".//{*}TextLine")


def Jpeg(root, p):
    return Image.open(next(root.rglob(p.stem + ".jpeg"))).convert("RGB")


def make(root, out):
    a = out / "assets"
    a.mkdir(parents=True)
    page, lines = scan(root, 1)
    # Enrollment block with visible ruling preserved in full width
    page.crop((0, 506, page.width, 1510)).save(
        a / "electors.webp", quality=94, method=4
    )
    cards = sorted(
        [(i, u, v) for i, group in spans.items() for u, v in group],
        key=lambda t: hashlib.sha256(f"Paris-{t}".encode()).digest(),
    )
    names = {}
    pieces = []
    for num in spans:
        im, lines = scan(root, num)
        for lo, hi in spans[num]:
            # Keep every horizontal pixel and add vertical context beyond annotated polygons.
            points = []
            for l in lines[lo - 1 : hi]:
                f = l.find("{*}Coords")
                if f is None:
                    f = l.find("{*}Baseline")
                points.extend(int(t.split(",")[1]) for t in f.attrib["points"].split())
            box = (
                0,
                max(0, min(points) - 18),
                im.width,
                min(im.height, max(points) + 20),
            )
            index = cards.index((num, lo, hi)) + 1
            doc = f"record_{index:02d}.webp"
            im.crop(box).save(a / doc, quality=93, method=4)
            pieces.append(dict(record=doc, image=num, lines=[lo, hi], bounds=box))
    (out / "clippings.json").write_text(json.dumps(pieces, indent=1) + "\n")
    # The ballot key is derived from a roll-first reading of the complete, original register.
    # The independent check in confirm.py parses the published text and re-joins by person.
    data = json.loads(Path(__file__).with_name("roll.json").read_text())
    ans = {"columns": ["".join(s.split(":")[1] for s in row) for row in data]}
    (out / "gt.json").write_text(json.dumps(ans) + "\n")
    if Path(__file__).with_name("entries.json").exists():
        readings = {}
        for p in pieces:
            raw = json.loads(Path(__file__).with_name("entries.json").read_text())
            readings[p["record"]] = raw[str(p["image"])][str(p["lines"][0])]
        (out / "readings.json").write_text(json.dumps(readings, indent=1) + "\n")
    print(len(pieces), ans)


if __name__ == "__main__":
    make(Path(sys.argv[1]), Path(sys.argv[2]))
