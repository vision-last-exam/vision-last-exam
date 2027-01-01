"""Check all 12 columns and map identities. If extracted, verify the DSM and all 576 movie frames."""

from pathlib import Path
import csv, io, sys, json, zipfile, xml.etree.ElementTree as ET
from PIL import Image
import cv2
import numpy as np

root = Path(sys.argv[1])
task = Path(__file__).resolve().parents[1]
assets = task / "environment/assets"
with zipfile.ZipFile(root / "Dataset S1.xlsx") as z:
    table = ET.fromstring(z.read("xl/worksheets/sheet2.xml"))
    strs = [
        "".join(n.itertext()) for n in ET.fromstring(z.read("xl/sharedStrings.xml"))
    ]
    cells = {c.attrib["r"]: c.findtext("{*}v") for c in table.iterfind(".//{*}c")}


def values(column):
    return [cells.get(column + str(i)) or "" for i in range(3, 303)]


with (assets / "profiles.csv").open() as f:
    cols = list(zip(*csv.reader(f)))
assert len(cols) == 13 and list(cols[0][3:]) == values("A")
links = {}
for col in cols[1:]:
    (key,) = [v for v in "BCDEFGHIJKLMNOPQRSTUVW" if values(v) == list(col[3:])]
    run = strs[int(cells[key + "2"])]
    links[run] = col[0]
    typ = int(run.split("-")[0][1:])
    # Classes with none, parallel only, transverse only and both in Table 1.
    bits = next(
        b
        for b, g in {
            "00": [1, 9],
            "10": [2, 3, 11],
            "01": [6, 7, 8, 10],
            "11": [4, 5, 12],
        }.items()
        if typ in g
    )
    assert "".join(col[1:3]) == bits
assert len(links) == 12
book = json.loads((task / "authoring/crosswalk.json").read_text())
maps = json.loads((task / "authoring/map_register.json").read_text())
assert len(maps) == len({row[0] for row in maps.values()}) == 34
expected = {
    links[record[0]]: int(i) for i, record in maps.items() if record[0] in links
}
sequence = [expected[k] for k in "ABCDEFGHIJKL"]
assert json.loads((task / "tests/gt.json").read_text()) == {"maps": sequence}
for key, (over, side, letter, col, event, map_no) in book.items():
    assert links[event] == letter and expected[letter] == map_no
print("All 12 matches to complete columns of S1 and S3 identifiers", sequence)
if len(sys.argv) > 2:
    for key, (code, shape) in maps.items():
        (path,) = Path(sys.argv[2]).rglob(code + "-DSM.tif")
        ds = Image.open(path)
        w, h, x, y = shape
        assert ds.size == (w, h)
        tie = ds.tag_v2[33922]
        assert round(-1000 * tie[3]) == x and round(tie[4] * 1000) == y + 288
        a = np.asarray(ds, dtype=np.float32)[y : y + 576, x : x + 1050]
        x1 = np.nan_to_num(a * 1000, nan=-8.0).clip(-8, 119)
        test = np.zeros((192, 350), dtype=np.float64)
        for di in range(3):
            for dj in range(3):
                test += x1[di::3, dj::3] / 9.0
        got = np.asarray(Image.open(assets / f"map_{int(key):02}.png"))
        assert np.max(abs(test * 2 + 16 - got)) <= 0.501
    print("34 surface maps agree to the rounding interval")
if len(sys.argv) > 2:
    paths = {p.stem: p for p in Path(sys.argv[2]).rglob("D*-*.avi")}
    assert len(paths) == 24
    frames = 0
    for id0, (over, side, *_) in book.items():
        assert over.split("-")[0] == side.split("-")[0]
        v = cv2.VideoCapture(str(paths[over]))
        n = int(v.get(cv2.CAP_PROP_FRAME_COUNT))
        for frame in range(n - 2):
            assert v.grab()
        ok, data = v.read()
        assert ok
        v.release()
        buf = io.BytesIO()
        Image.fromarray(data[:, :, 0]).save(buf, "WEBP", quality=85)
        assert buf.getvalue() == (assets / f"run_{int(id0):02}_late.webp").read_bytes()
        frames += 1
        for which, name, step, start, n, box, quality, ncol in [
            ("impact", over, 8, 16, 12, (0, 76, 264, 352), 87, 4),
            ("plan", over, 4, 156, 19, (0, 168, 640, 312), 90, 1),
            ("side", side, 8, 12, 16, (0, 56, 276, 352), 88, 4),
        ]:
            v = cv2.VideoCapture(str(paths[name]))
            l, t, r, b = box
            image = Image.new("L", ((r - l) * ncol, (b - t) * (n // ncol)))
            i = 0
            for frame in range(start + (n - 1) * step + 1):
                if frame < start or (frame - start) % step:
                    assert v.grab()
                else:
                    ok, data = v.read()
                    assert ok
                    piece = Image.fromarray(data[:, :, 0]).crop(box)
                    image.paste(piece, (i % ncol * (r - l), i // ncol * (b - t)))
                    i += 1
            v.release()
            assert i == n
            frames += i
            buf = io.BytesIO()
            image.save(buf, "WEBP", quality=quality, method=5)
            assert (
                buf.getvalue()
                == (assets / f"run_{int(id0):02}_{which}.webp").read_bytes()
            )
    assert frames == 576
    print("S2 checked", frames, "frames")
