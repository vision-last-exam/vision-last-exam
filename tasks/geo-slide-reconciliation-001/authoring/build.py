"""Extract the matching overhead records in S1 through S3 from Lin et al.
Run with the original workbook, all S2 AVI files and S3 DSM TIFFs extracted into a folder.
"""

from pathlib import Path
import csv, json, hashlib, re, sys, zipfile
import xml.etree.ElementTree as ET
import numpy as np
from PIL import Image
import cv2


def readxlsx(path):
    with zipfile.ZipFile(path) as z:
        st = [
            "".join(a.itertext()) for a in ET.fromstring(z.read("xl/sharedStrings.xml"))
        ]
        table = ET.fromstring(z.read("xl/workbook.xml"))
        for j, tab in enumerate(table.findall(".//{*}sheet"), 1):
            rows = []
            for row in ET.fromstring(z.read(f"xl/worksheets/sheet{j}.xml")).findall(
                ".//{*}row"
            ):
                out = {}
                for v in row.findall("{*}c"):
                    val = v.findtext("{*}v")
                    if val is not None:
                        out[re.sub(r"\d+", "", v.attrib["r"])] = (
                            st[int(val)] if v.attrib.get("t") == "s" else val
                        )
                if out:
                    rows.append(out)
            yield tab.attrib["name"], rows


def names(key):
    return key.split("-")[0]


def series(base):
    paths = {
        p.stem: p
        for p in base.rglob("D*-*.avi")
        if re.fullmatch("D[0-9]+-[0-9]+", p.stem)
    }
    expected = {"D" + str(k) for k in range(1, 13)}
    assert len(paths) == 24 and set(map(names, paths)) == expected
    # Classify by viewpoint from S2. Suffixes and event timing are distinct.
    plans = [v for v in paths if v.endswith(("-1", "-2"))]
    sides = {names(v): v for v in paths if v not in plans}
    assert set(map(names, plans)) == set(sides) == expected
    return (
        paths,
        sorted(plans, key=lambda v: hashlib.sha256(("views/" + v).encode()).digest()),
        sides,
    )


def frames(src, indices):
    v = cv2.VideoCapture(str(src))
    assert v.isOpened()
    out = []
    for t in range(max(indices) + 1):
        ok, q = v.read()
        assert ok and q.shape == (480, 640, 3)
        if t in indices:
            out.append(q[:, :, 0])
    v.release()
    return np.stack(out)


def deposits(d):
    from PIL import Image
    import numpy as np
    import io

    for path, source in d:
        with Image.open(source) as m:
            _, _, _, x0, y0, _ = m.tag_v2[33922]
            assert m.tag_v2[33550][:2] == (0.001, 0.001)
            # 0 to 1050 mm along bed, 288 mm on either side.
            x, y = round(-1000 * x0), round(y0 * 1000) - 288
            plate = np.array(m.crop((x, y, x + 1050, y + 576)), np.float32) * 1000
            plate = np.nan_to_num(plate, nan=-8.0, neginf=-8.0, posinf=119.0)
            height = plate.clip(-8, 119).reshape(192, 3, 350, 3).mean((1, 3))
            yield (
                path,
                (np.rint(2 * height) + 16).astype("u1"),
                [m.width, m.height, x, y],
            )


def resting(path):
    v = cv2.VideoCapture(str(path))
    n = int(v.get(cv2.CAP_PROP_FRAME_COUNT))
    v.set(cv2.CAP_PROP_POS_FRAMES, n - 2)
    ok, fr = v.read()
    v.release()
    assert ok
    return fr[:, :, 0]


def links(name):
    # The overhead file labelled D7-1 has the deposit recorded as D7-2.
    # Confirm independently on the orthophotos (not included in the task).
    return "D7-2" if name == "D7-1" else name


def add_maps(src, dest, views, profiles, book, out):
    files = {p.name.split("-DSM")[0]: p for p in src.rglob("D*-DSM.tif")}
    assert len(files) == 34
    order = sorted(
        files, key=lambda n: hashlib.sha256(("relief-v3/" + n).encode()).digest()
    )
    targets = []
    records = {}
    for it, (tag, h, t) in enumerate(
        deposits((name, files[name]) for name in order), 1
    ):
        Image.fromarray(h).save(dest / f"map_{it:02}.png")
        records[it] = [tag, t]
    for tag in profiles:
        targets.append(order.index(tag) + 1)
    for i in book:
        book[i].extend([links(book[i][0]), order.index(links(book[i][0])) + 1])
    (out / "map_register.json").write_text(json.dumps(records, indent=1) + "\n")
    return targets


def compose(src, out):
    dest = out / "assets"
    dest.mkdir(parents=True, exist_ok=False)
    files, views, sides = series(src)
    # Table 1 records which designs have a discontinuity parallel to the base.
    layered = {"D2", "D3", "D4", "D5", "D11", "D12"}
    profiles = sorted(
        [links(v) for v in views],
        key=lambda v: hashlib.sha256(("velocity-v3/" + v).encode()).digest(),
    )
    x = next(src.rglob("Dataset S1.xlsx"))
    table = dict(readxlsx(x))["Velocity magnitude at t=0.2 s"]
    names0 = {v: k for k, v in table[1].items()}
    assert len(names0) == 22 and len(table) == 302
    with (dest / "profiles.csv").open("w", newline="") as f:
        w = csv.writer(f)
        letters = list("ABCDEFGHIJKL")
        w.writerow(["x_m"] + letters)
        w.writerow(["parallel"] + [int(names(p) in layered) for p in profiles])
        crossed = {"D4", "D5", "D6", "D7", "D8", "D10", "D12"}
        w.writerow(["transverse"] + [int(names(p) in crossed) for p in profiles])
        for r in table[2:]:
            w.writerow([r["A"]] + [r.get(names0[p], "") for p in profiles])
    book = {}
    m = []
    for i, tag in enumerate(views, 1):
        label = letters[profiles.index(links(tag))]
        m.append(label)
        side = sides[names(tag)]
        book[i] = [tag, side, label, names0[links(tag)]]
        Image.fromarray(resting(files[tag])).save(
            dest / f"run_{i:02}_late.webp", quality=85
        )
        sky = frames(files[tag], range(156, 229, 4))[:, 168:312, :]
        Image.fromarray(np.vstack(sky)).save(
            dest / f"run_{i:02}_plan.webp", method=5, quality=90
        )
        early = frames(files[tag], range(16, 105, 8))[:, 76:352, :264]
        Image.fromarray(np.vstack([np.hstack(v) for v in np.split(early, 3)])).save(
            dest / f"run_{i:02}_impact.webp", method=5, quality=87
        )
        sideframes = frames(files[side], range(12, 133, 8))[:, 56:352, :276]
        Image.fromarray(
            np.vstack([np.hstack(v) for v in np.split(sideframes, 4)])
        ).save(dest / f"run_{i:02}_side.webp", method=5, quality=88)
    targets = add_maps(src, dest, views, profiles, book, out)
    print(json.dumps(book))
    print(sum(p.stat().st_size for p in dest.iterdir()))
    (out / "crosswalk.json").write_text(json.dumps(book, indent=1) + "\n")
    (out / "gt.json").write_text(json.dumps({"maps": targets}) + "\n")


if __name__ == "__main__":
    compose(*map(Path, sys.argv[1:]))
