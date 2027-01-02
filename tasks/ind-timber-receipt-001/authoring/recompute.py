"""Read the original Stack-LAUT ledger, regenerate both views and check cross-cut agreement.
Requires laspy, OpenCV, NumPy and SciPy.
"""

import hashlib
import io
import json
import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

import cv2 as cv
import numpy as np
from raster import scan
from scipy.spatial.distance import cdist

base = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(base / "solution"))
from solve import segment


def rows(path):
    with zipfile.ZipFile(path) as z:
        name = next(p for p in z.namelist() if p.endswith("stack_1.xlsx"))
        w = zipfile.ZipFile(io.BytesIO(z.read(name)))
    table = ET.fromstring(w.read("xl/worksheets/sheet1.xml"))
    pairs = {}
    for row in table.findall(".//{*}row"):
        cells = [
            c
            for c in row.findall("{*}c")
            if c.find("{*}v") is not None and c.get("t", "n") == "n"
        ]
        if len(cells) == 2:
            k, v = [int(c.find("{*}v").text) for c in cells]
            pairs[k] = v
    assert sorted(pairs) == list(range(1, 25))
    return pairs


def ledger(path):
    with zipfile.ZipFile(path) as z:
        raw = (
            z.read(next(p for p in z.namelist() if p.endswith("stack_1.csv")))
            .decode("utf-8-sig")
            .splitlines()
        )
    h = raw[0].split(";")
    assert h[0] == "Nr." and h[4:6] == ["Lg", "Ln"]
    return {
        int(s[0]): (int(s[4]), int(s[5]))
        for line in raw[1:]
        if len(s := line.split(";")) == len(h) and s[0]
    }


def main(las, assignment, measurements):
    data = json.loads((base / "authoring/registration.json").read_text())
    with open(las, "rb") as stream:
        assert hashlib.file_digest(stream, "sha256").hexdigest() == data["las_sha256"]
    k = rows(assignment)
    v = ledger(measurements)
    tags = data["tags_in_paint_order"]
    assert len(v) == 162 and len(set(tags)) == 24
    near, far = scan(las)
    anchors = []
    for name, D, key in [
        ("near", near, "first_preview"),
        ("far", far, "second_preview"),
    ]:
        supplied = cv.imread(str(base / "environment/assets" / (name + ".png")), -1)
        assert np.array_equal(supplied, D)
        # Display guides were read in an 80 pixel/m preview with the documented origin.
        uv = np.rint((np.float64(data[key]) + 0.5) * 3.125 - [50, 62.5] - 0.5)
        anchors.append(uv)
    expected = sorted((l, int(x), int(y)) for l, (x, y) in zip(tags, anchors[0]))
    supplied = (base / "environment/assets/tags.csv").read_text().splitlines()[1:]
    assert [",".join(map(str, r)) for r in expected] == supplied
    out = []
    for i, (x, y) in enumerate(zip(*anchors), 1):
        n = k[i]
        gross, net = v[n]
        out.append(dict(paint=i, tag=tags[i - 1], mill=n, gross_cm=gross, net_cm=net))
    lot = "".join(sorted(q["tag"] for q in out if q["net_cm"] == 400))
    assert len(lot) == 4 and set(q["net_cm"] for q in out) == {400, 450}
    idx = max(
        (j for j in range(len(out)) if out[j]["net_cm"] == 400),
        key=lambda j: out[j]["gross_cm"],
    )
    assert sorted(q["gross_cm"] for q in out if q["net_cm"] == 400) == [
        405,
        405,
        408,
        445,
    ]
    assert min(q["gross_cm"] for q in out if q["net_cm"] == 450) >= 454
    oracle = json.loads((base / "tests/gt.json").read_text())
    assert tags[idx] == oracle["tag"]
    # Check plant identities against estimated centre distances at both painted ends.
    check = []
    for win in [5, 7, 9]:
        F = []
        for im, xy in zip([near, far], anchors):
            faces = segment(im, window=win, residual=7, minrad=12)
            dist = cdist(xy, faces[:, :2])
            which = dist.argmin(1)
            assert len(set(which)) == 24 and np.all(dist.min(1) < faces[which, 3])
            F.append(faces[which, :3] * [4, 4, 1])
        L = np.linalg.norm(F[1] - F[0], axis=1)
        I = np.argsort(L)
        assert "".join(sorted(tags[i] for i in I[:4])) == lot
        assert L[I[4]] - L[I[3]] > 25 and I[3] == idx
        delta = L - np.array([10 * q["gross_cm"] for q in out])
        assert 80 <= delta.min() and delta.max() <= 240
        farcentre = F[1][idx, :2] / 4
        assert np.rint(farcentre).astype(int).tolist() == oracle["far"]
        check.append(
            dict(
                window=win,
                far_pixel=farcentre.tolist(),
                gap_mm=float(L[I[4]] - L[I[3]]),
                distance_mm_by_paint=L.round(2).tolist(),
            )
        )
    print(
        json.dumps(
            dict(answer=oracle, short_lot=lot, source=out, checks=check), indent=2
        )
    )


if __name__ == "__main__":
    main(*sys.argv[1:])
