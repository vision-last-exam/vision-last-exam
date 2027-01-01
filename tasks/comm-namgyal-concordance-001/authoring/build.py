"""Exhaustively enroll plates with two or more occurrences, independent of form."""

import re
from pathlib import Path
from xml.etree import ElementTree as ET
import zipfile
import random
import sys
import json
from PIL import Image


def source_text(z):
    for n in sorted(z.namelist()):
        if not n.endswith(".xml") or "/page/" not in n or n.startswith("__"):
            continue
        page = ET.fromstring(z.read(n))
        seq = ""
        boxes = []
        for i, line in enumerate(page.findall(".//{*}TextLine"), 1):
            raw = line.findtext("{*}TextEquiv/{*}Unicode") or ""
            t = re.sub(r"[་༌\s]", "", raw)
            poly = line.find("{*}Coords").get("points")
            x, y = zip(*(map(int, v.split(",")) for v in poly.split()))
            boxes += [(i, [min(x), min(y), max(x), max(y)])] * len(t)
            seq += t
        yield n, seq, boxes


def build(source, dest):
    book = zipfile.ZipFile(next(source.glob("*UnicodeAnnotations.zip")))
    assets = dest / "assets"
    assets.mkdir(parents=True, exist_ok=False)
    selected = []
    sizes = []
    grams = {}
    physical = {}
    alternate = []
    total = 0
    count = 0
    for path, s, box in source_text(book):
        total += 1
        # Optional o over hA is irrelevant to the vowel on the preceding syllable.
        occ = list(re.finditer("སྭ(ཱ?)ཧཱོ?(?![\\u0f72-\\u0fbc])", s))
        if len(occ) < 2:
            continue
        base = s.replace("།", "")
        chunks = {base[i : i + 10] for i in range(len(base) - 9)}
        dup = [
            k
            for k, u in grams.items()
            if len(chunks & u) > 0.8 * min(len(u), len(chunks))
        ]
        assert len(dup) <= 1
        if dup:
            old = physical[dup[0]]
            selected.remove(old)
            alternate.append([old["path"], path, old["spelling"]])
            count -= len(old["where"])
            del grams[dup[0]]
        grams[path] = chunks
        key = path
        count += len(occ)
        loc = [(m[0], box[m.start()], box[m.end() - 1]) for m in occ]
        form = "".join("L" if m[1] else "S" for m in occ)
        l = min(b[1][1] for b in box)
        u = max(b[1][3] for b in box)
        physical[key] = dict(
            path=path, spelling=form, where=loc, box=[max(0, l - 30), u + 30]
        )
        selected.append(physical[key])
    print("all", total, "selected", len(selected), "forms", count, flush=True)
    assert (total, len(selected), count) == (508, 33, 125)
    assert len(alternate) == 10
    (dest / "repeats.json").write_text(json.dumps(alternate, indent=1) + "\n")
    random.Random(593102).shuffle(selected)
    gold = []
    for i, row in enumerate(selected, 1):
        pic = row["path"].replace("/page/", "/").replace(".xml", ".jpg")
        f = assets / f"F{i:02}.webp"
        with Image.open(book.open(pic)) as image:
            start, stop = row["box"]
            row["box"][1] = min(stop, image.height)
            field = image.crop((0, start, image.width, row["box"][1]))
            field.convert("L").save(f, format="WEBP", method=3, quality=75)
            sizes.append((image.size, f.stat().st_size))
        print(i, row["path"].split("/")[-1], row["spelling"], flush=True)
        if len(set(row["spelling"])) == 2:
            gold.append(i)
    (dest / "forms.json").write_text(
        json.dumps(selected, ensure_ascii=False, indent=1) + "\n"
    )
    (dest / "gt.json").write_text(json.dumps({"mixed": gold}) + "\n")
    print("bytes", sum(s for size, s in sizes), gold)


def slips(source, dest):
    from confirm import check
    import csv

    check(source, dest, True)
    lines = json.loads((dest / "readings.json").read_text())
    records = []
    counts = {}
    for ix in range(1, 34):
        w = re.findall(r"[^\s/]+", " ".join(lines[str(ix)]))
        for j, v in enumerate(w[:-1]):
            if v in ("swA", "swa") and w[j + 1] in ("hA", "hA+o"):
                left = " ".join(w[max(j - 4, 0) : j])
                right = " ".join(w[j + 2 : j + 6])
                records.append((left, v + " " + w[j + 1], right))
                counts.setdefault((left, right), set()).add(v)
    assert (
        len(records) == 125
        and len(counts) == 122
        and all(len(h) == 1 for h in counts.values())
    )
    random.Random(813571).shuffle(records)
    with open(dest / "assets" / "slips.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["before", "reading", "after"])
        w.writerows(records)


if __name__ == "__main__":
    source, dest = map(Path, sys.argv[1:])
    build(source, dest)
    slips(source, dest)
