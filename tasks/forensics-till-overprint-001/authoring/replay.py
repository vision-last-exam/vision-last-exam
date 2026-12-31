"""Verify the price boxes and replay the two printing passes. Supply the Parquet directory."""
from collections import Counter
import re
import pyarrow.parquet as pq
import hashlib
import json
import sys
from pathlib import Path

import cv2 as cv
import numpy as np

HERE = Path(__file__).resolve().parent
TASK = HERE.parent
ASSETS = TASK / "environment" / "assets"


def load(p):
    return json.loads(p.read_text(encoding="utf-8"))


def digest(p):
    h = hashlib.sha256()
    with p.open("rb") as fp:
        for block in iter(lambda: fp.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


source = load(HERE / "source.json")
manifest = load(HERE / "manifest.json")
oracle = load(TASK / "solution" / "records.json")


def check_image(name, a, quality=94):
    ext = Path(name).suffix
    settings = ([cv.IMWRITE_JPEG_QUALITY, quality] if ext == ".jpg"
                else [cv.IMWRITE_PNG_COMPRESSION, 6])
    encoded = cv.imencode(ext, a, settings)[1]
    if hashlib.sha256(encoded).hexdigest() != manifest[name]:
        actual = cv.imread(str(ASSETS / name), cv.IMREAD_UNCHANGED)
        simulated = cv.imdecode(encoded, cv.IMREAD_UNCHANGED)
        delta = np.abs(actual.astype(float) - simulated)
        assert delta.max() <= 3 and delta.mean() < 0.02, (name, delta.max(), delta.mean())
        print(name, "minor codec difference", float(delta.mean()))


def columns(rows):
    out = {}
    for index, row in enumerate(rows):
        labels = json.loads(row["ground_truth"])["valid_line"]
        lines = [v for v in labels if v["category"] == "menu.price"]
        words = [[w for w in ln["words"] if w["is_key"] == 0] for ln in lines]
        if len(lines) < 3 or not all(len(v) == 1 for v in words):
            continue
        total = ["".join(w["text"] for w in ln["words"] if w["is_key"] == 0)
                 for ln in labels if ln["category"] == "sub_total.subtotal_price"]
        prices = [v[0]["text"] for v in words]
        if len(total) != 1 or not all(re.fullmatch("[0-9,.]+", v) for v in prices + total):
            continue

        def amount(text):
            return int(re.sub(r"[,.]", "", text.removesuffix(".00")))

        if sum(map(amount, prices)) != amount(total[0]):
            continue
        im = cv.imdecode(np.frombuffer(row["image"]["bytes"], np.uint8), 0)
        ann = []
        for (word,), price in zip(words, prices):
            q = word["quad"]
            poly = np.float32([[q[f"x{i}"], q[f"y{i}"]] for i in range(1, 5)])
            w, h = size(poly)
            ann.append((float(poly[:, 1].mean()), amount(price), poly, float(w), float(h)))
        cells = []
        for _, v, poly, w, h in sorted(ann):
            x, y = poly.mean(axis=0)
            scale = min(198/w, 32/np.median([s[4] for s in ann]))
            dx, dy = (poly[1] - poly[0]) + (poly[2] - poly[3])
            angle = float(np.rad2deg(np.arctan2(dy, dx)))
            matrix = cv.getRotationMatrix2D((float(x), float(y)), angle, float(scale))
            matrix[:, 2] += np.array([118., 24.]) - np.array([x, y])
            patch = cv.warpAffine(im, matrix, (236, 48), flags=cv.INTER_CUBIC,
                                  borderMode=cv.BORDER_REPLICATE)
            hi, lo = np.percentile(patch, 85), np.percentile(patch, 3)
            ink = np.clip((hi - patch.astype("f")) / (hi - lo), 0, 1)
            cells.append((v, ink, poly))
        out[index] = cells
    return out


def size(poly):
    d = np.linalg.norm
    return ((d(poly[0]-poly[1]) + d(poly[2]-poly[3])) * .5,
            (d(poly[0]-poly[3]) + d(poly[1]-poly[2])) * .5)


def layout(cells, n):
    sheet = np.zeros((n * 68 + 26, 266), "f")
    h = np.median([size(q)[1] for _, _, q in cells])
    x = np.abs(np.arange(236)-118)
    y = np.abs(np.arange(48)[:, None]-24)
    for i, (_, ink, quad) in enumerate(cells):
        w, height = size(quad)
        width = min(198, w * 32 / h)
        height = min(198/w, 32/h) * height
        mask = np.clip((width/2 + 8 - x)/5, 0, 1) * np.clip((height/2 + 2 - y)/3, 0, 1)
        sheet[i*68+15:i*68+63, 15:251] = ink * mask
    return sheet


def blend(up, rev):
    n = max(len(up), len(rev))
    a, b = layout(up, n), np.flip(layout(rev, n)).copy()
    h, w = a.shape
    rot = cv.getRotationMatrix2D((w/2, h/2), -3.2, 1.)
    rot[:, 2] += np.array([10., -8.])
    b = cv.warpAffine(b, rot, (w, h))
    return np.uint8(np.rint(251 * np.exp(-1.55*a - 1.29*b)))


def main(base):
    bank, hashes = {}, {}
    for entry in source["split_files"]:
        file = base / entry["url"].split("/")[-1]
        assert digest(file) == entry["sha256"]
        split = file.name.split("-")[0]
        rows = pq.read_table(file).to_pylist()
        for i, line in columns(rows).items():
            hashes[split, i] = hashlib.sha256(rows[i]["image"]["bytes"]).hexdigest()
            bank[split, i] = line
    seq = {k: tuple(t[0] for t in v) for k, v in bank.items()}
    unique = Counter(seq.values())
    chosen = set()
    for key, sides in source["rolls"].items():
        photo = {}
        for side, spec in sides.items():
            idx = spec["split"], spec["row"]
            assert spec["sha256"] == hashes[idx]
            chosen.add(idx)
            photo[side] = bank[idx]
            raw = [dict(amount=amt, quad=q.astype(int).tolist()) for amt, _, q in photo[side]]
            assert raw == spec["entries"] == oracle[key+side]
        check_image(key + ".png", blend(photo["U"], photo["R"]))
    assert chosen == {k for k, v in seq.items() if unique[v] == 1}
    print(len(chosen), "bills and all layers verified")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
