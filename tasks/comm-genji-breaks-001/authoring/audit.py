"""Collation, reverse lookup and optional verification against the two CODH archives."""
import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
import sys
import zipfile

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "environment" / "assets"
sys.path.insert(0, str(ROOT / "solution"))
from recover import fold, solve, windows

DATA = json.loads((ROOT / "solution" / "readings.json").read_text())
GT = json.loads((ROOT / "tests" / "gt.json").read_text())
ANCHORS = json.loads((ROOT / "authoring" / "anchors.json").read_text())


def edit(a, b):
    old = list(range(len(b)+1))
    for i, x in enumerate(a, 1):
        row = [i]
        for j, y in enumerate(b, 1):
            row.append(min(old[j]+1, row[-1]+1, old[j-1]+int(x != y)))
        old = row
    return old[-1]


def audit_strings():
    assert solve(DATA) == GT
    options = list(windows(DATA["leaves"]))
    assert len(options) == 360
    assert len(DATA["quotes"]) == 24
    assert sum(len(s) for p in DATA["leaves"] for s in p) == 1302
    print("Q   page column count   quotation       min H  other-boundary edit  adjacent split edit")
    for number, original in enumerate(DATA["quotes"], 1):
        truth = GT[str(number)]
        hamming, other, shift = [], [], []
        for loc, tok in options:
            a, b = fold(original), fold(tok)
            assert len(a) == len(b) == 10
            if loc == truth:
                assert original == tok
                continue
            hamming.append(sum(x != y for x,y in zip(a,b)))
            # Even allowing an iteration sign to stand for any one symbol
            # cannot close the positional gap.
            assert sum(x != y and y not in "ゝ〱" for x,y in zip(a,b)) >= 6
            if loc[:2] != truth[:2]:
                other.append(edit(a,b))
            elif abs(loc[2]-truth[2]) == 1:
                shift.append(edit(a,b))
        assert len(hamming) == 359 and len(other) == 355
        assert min(hamming) >= 6 and min(other) >= 6 and set(shift) == {2}
        print(f"{number:2}", *truth, original, min(hamming), min(other), min(shift))


def contrast(im, box):
    x,y,w,h = box
    assert 0 <= x < x+w <= im.width and 0 <= y < y+h <= im.height
    patch = np.asarray(im.crop((x,y,x+w,y+h)).convert("L"), dtype=float)
    return float(np.percentile(patch,90) - np.percentile(patch,2))


def audit_pixels(folder):
    assert set(ANCHORS["digests"]) == {p.name for p in ASSETS.iterdir()}
    for name,digest in ANCHORS["digests"].items():
        assert hashlib.sha256((ASSETS/name).read_bytes()).hexdigest() == digest
    plates = [Image.open(ASSETS/f"quotes_{i}.png") for i in range(1,4)]
    pages = [Image.open(ASSETS/f"leaf_{i}.jpg") for i in range(1,9)]
    values = []
    for i, leaf in enumerate(ANCHORS["leaves"]):
        assert len(leaf["columns"]) == 10 and pages[i].size == (1040,1250)
        prev = 1040
        for col, text in zip(leaf["columns"], DATA["leaves"][i]):
            assert len(col) == len(text)
            cx = np.mean([x+w/2 for x,y,w,h in col])
            assert prev > cx
            prev = cx
            centers = [y+h/2 for x,y,w,h in col]
            assert all(a<b for a,b in zip(centers,centers[1:]))
            values.extend(contrast(pages[i],b) for b in col)
    assert len(values) == 1302 and min(values) > 80
    print("Minimum manuscript contrast", min(values))
    values.clear()
    if folder:
        folder.mkdir(exist_ok=True, parents=True)
    for i, quote in enumerate(ANCHORS["quotes"]):
        src = plates[i//8]
        assert src.size == (1440,1056)
        assert len(quote["boxes"]) == 10
        values.extend(contrast(src, b) for b in quote["boxes"])
        p,c,k = GT[str(i+1)]
        columns = ANCHORS["leaves"][p-1]["columns"]
        targets = columns[c-1][-k:] + columns[c][:10-k]
        if folder:
            sheet = Image.new("RGB",(1000,284),"white")
            draw = ImageDraw.Draw(sheet)
            for r, (im, boxes) in enumerate([(src,quote["boxes"]), (pages[p-1],targets)]):
                for n, (x,y,w,h) in enumerate(boxes):
                    patch = im.crop((x-5,y-5,x+w+5,y+h+5))
                    patch.thumbnail((94,136))
                    sheet.paste(patch,(100*n+50-patch.width//2,r*142+71-patch.height//2))
            draw.line((k*100,0,k*100,283),fill="#a9301f",width=3)
            sheet.save(folder/f"Q{i+1:02}.png")
    assert len(values) == 240 and min(values) >= 139
    print("Minimum print contrast", min(values))


def extract(book, archive):
    pages = {}
    rows = archive.read(f"{book}/{book}_coordinate.csv").decode("utf-8").splitlines()
    for u,name,x,y,block,index,w,h in csv.reader(rows[1:]):
        if block != "B0001":
            continue
        page = pages.setdefault(name, [])
        x,y,w,h = map(int,(x,y,w,h))
        if not page or y+h/2 < page[-1][-1][1]+page[-1][-1][3]/2-500:
            page.append([])
        page[-1].append((x,y,w,h,chr(int(u[2:],16))))
    return pages


def coords(chars, x0, y0, left, top, sx, sy):
    result = []
    for x,y,w,h,_ in chars:
        xa = round((x-x0)*sx+left)
        xb = round((x+w-x0)*sx+left)
        ya = round((y-y0)*sy+top)
        yb = round((y+h-y0)*sy+top)
        result.append([xa,ya,xb-xa,yb-ya])
    return result


def audit_source(folder):
    for book, kind in [("200003803","quotes"), ("200010454","leaves")]:
        with zipfile.ZipFile(folder/f"{book}.zip") as archive:
            pages = extract(book,archive)
            for i, entry in enumerate(ANCHORS[kind]):
                name = entry["id"]
                columns = pages[name]
                raw = archive.read(f"{book}/images/{name}.jpg")
                im = Image.open(io.BytesIO(raw)).convert("RGB")
                if kind == "quotes":
                    z = entry["first"]-1
                    seq = columns[entry["column"]-1][z:z+10]
                    assert "".join(g[-1] for g in seq) == DATA[kind][i]
                    xl,yt,xr,yb = entry["frame"]
                    x,y,w,h = entry["dest"]
                    assert coords(seq,xl,yt,x,y,w/(xr-xl),h/(yb-yt)) == entry["boxes"]
                    source = im.crop(entry["frame"]).resize((w,h),Image.Resampling.LANCZOS)
                    actual = Image.open(ASSETS/f"quotes_{i//8+1}.png").crop((x,y,x+w,y+h))
                else:
                    assert ["".join(g[-1] for g in col) for col in columns] == DATA[kind][i]
                    assert [coords(col,64,200,0,0,.625,.625) for col in columns] == entry["columns"]
                    source = im.crop((64,200,1728,2200)).resize((1040,1250),Image.Resampling.LANCZOS)
                    stream = io.BytesIO()
                    source.save(stream,"JPEG",quality=94,subsampling=0)
                    stream.seek(0)
                    source = Image.open(stream)
                    actual = Image.open(ASSETS/f"leaf_{i+1}.jpg")
                # JPEG libraries may differ by a few luminance levels.
                mae = np.mean(abs(np.asarray(actual,dtype=float)-np.asarray(source,dtype=float)))
                assert mae < 1.0, (name,mae)
        print(book, "source readings, anchors and pixels verified")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, help="folder containing the two CODH ZIPs")
    parser.add_argument("--output", type=Path, help="directory for reverse-lookup images")
    args = parser.parse_args()
    audit_strings()
    audit_pixels(args.output)
    if args.source:
        audit_source(args.source)
