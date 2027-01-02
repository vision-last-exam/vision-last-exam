"""Verify source records. Supply the directory with the two original Zenodo files."""
import csv
import zipfile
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


def trace(im):
    b, g, r = cv.split(im.astype(np.int32))
    mask = (g > 115) & (g - r > 42) & (g - b > 42)
    _, labels, boxes, _ = cv.connectedComponentsWithStats(mask.astype(np.uint8))
    keep = np.zeros(im.shape[:2], np.uint8)
    for i, (x, y, w, h, _) in enumerate(boxes[1:], 1):
        if x >= 1230 and x + w > 1450 and (w > 55 or h > 45 or (x > 1500 and h > 24)):
            keep[labels == i] = 255
    return keep[:650, 1230:1920]



def stroke_mask(im):
    blue, green, red = cv.split(im.astype(np.int16))
    mask = (green-red > 45) & (green-blue > 45) & (green > 120)
    blobs = cv.dilate(mask.astype("uint8"), np.ones((8, 24), "uint8"))
    _, labels, stats, _ = cv.connectedComponentsWithStats(blobs)
    for idx, (x, y, w, h, count) in enumerate(stats[1:], 1):
        if 272 <= w < 335 and x < 1340 and 46 <= h <= 62:
            mask[labels == idx] = False
    mask[:, :1230] = False
    mask[635:] = False
    mask2 = cv.morphologyEx(mask.astype("uint8"), cv.MORPH_CLOSE, np.ones((3, 3), "uint8"))
    _, labels, stats, _ = cv.connectedComponentsWithStats(mask2)
    keep = 1 + stats[1:, 4].argmax()
    return (255 * (mask & (labels == keep))).astype("uint8")[:650, 1230:]


def main(folder):
    archive = folder / "images.zip"
    table = folder / "Measurements and classification.csv"
    assert digest(archive) == source["source_archive"]
    assert digest(table) == source["measurements"]
    data = load(ASSETS / "inspection.json")
    montage = cv.imread(str(HERE / "perimeters.png"))
    with zipfile.ZipFile(archive) as z, table.open(encoding="utf-8-sig") as file:
        rows = csv.reader(file, delimiter=";")
        next(rows)
        dims = {}
        for row in rows:
            if not row:
                continue
            key, vb, area, _, _ = row
            if all(f"{key} ({i}).jpg" in z.namelist() for i in [1, 2, 3]):
                dims[key] = [round(float(v.replace(",", ".")) * 100) for v in (vb, area)]
        cohort = {k for k, (w, a) in dims.items() if 80 <= w < 120}
        records = source["records"]
        assert len(dims) == 82 and len(cohort) == 21
        assert {records[k]["insert"] for k in data["specimens"]} == cohort
        assert set(records) == set(data["specimens"]) | set(data["examples"])
        assert not cohort.intersection(records[k]["insert"] for k in data["examples"])
        for j, (name, spec) in enumerate(records.items()):
            key = spec["insert"]
            assert dims[key] == [spec["max_width_001mm"], spec["area_001mm2"]]
            readings = dims[key] + [spec["perimeter_001mm"]]
            is_ref = name in data["examples"]
            if is_ref:
                assert data["examples"][name] == [spec["scale"], *readings]
            else:
                assert data["specimens"][name] == spec["scale"]
                assert oracle[name] == readings
            images = []
            for f in spec["files"]:
                assert f["name"].startswith(key + " (")
                buf = z.read(f["name"])
                assert hashlib.sha256(buf).hexdigest() == f["sha256"]
                images.append(cv.imdecode(np.frombuffer(buf, np.uint8), 1))
            b, g, r = cv.split(images[0].astype(np.int16))
            assert not np.any((g > 130) & (g - b > 52) & (g - r > 52))
            x, y, w, h = spec["C_readout_xywh"]
            u, v = (j % 3) * 393 + 63, (j // 3) * 75 + 3
            expected = montage[v:v+h, u:u+w]
            difference = cv.absdiff(images[2][y:y+h, x:x+w], expected)
            assert difference.max() <= 3 and difference.mean() < .02
            crop = images[0][:650, 1230:1920].copy()
            place = "examples/" if is_ref else "specimens/"
            check_image(place + name + ".jpg", crop, 96)
            roi = trace(images[1]) | trace(images[2])
            assert np.array_equal(roi, cv.imread(str(HERE / "marks" / (name + ".png")), 0))
            if is_ref:
                crop[roi > 0] = (10, 238, 12)
                check_image(place + name + "_trace.png", crop)
            else:
                for suffix, shot in zip(("_first", "_both"), images[1:]):
                    reference = cv.imread(str(HERE / "strokes" / (name + suffix + ".png")), 0)
                    assert np.array_equal(stroke_mask(shot), reference)
        print(len(cohort), "queries and", len(data["examples"]), "examples verified")
        print("Compare the C readings in perimeters.png to perimeter_001mm in source.json.")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
