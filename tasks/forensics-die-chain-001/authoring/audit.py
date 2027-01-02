"""Run offline. Optionally pass the folder of original JPEGs to replay every crop."""

import hashlib
import json
from pathlib import Path
import sys
import random
import csv
from urllib.parse import urlparse

import cv2 as cv
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
cv.setNumThreads(1)


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def replay(raw, spec):
    src = cv.imread(str(raw), cv.IMREAD_GRAYSCALE)
    contours = cv.findContours(
        (src < 229).astype("uint8"), cv.RETR_EXTERNAL, cv.CHAIN_APPROX_NONE
    )[0]
    center_raw, radius = cv.minEnclosingCircle(max(contours, key=cv.contourArea))
    assert list(center_raw) == spec["center_xy"] and int(radius) == spec["width"]
    size = spec["width"]
    center = np.asarray(spec["center_xy"])
    M = cv.getRotationMatrix2D(tuple(center), spec["ccw_degrees"], 1)
    M[:, 2] += (size - 1) / 2 - center
    rotated = cv.warpAffine(src, M, (size, size), flags=cv.INTER_CUBIC)
    crop = cv.resize(rotated, (464, 464), interpolation=cv.INTER_AREA)
    yy, xx = np.mgrid[:464, :464] - 231.5
    inside = xx**2 + yy**2 < 230**2
    lo, hi = np.percentile(crop[inside], [0.2, 99.8])
    assert np.allclose([lo, hi], [spec["low"], spec["high"]])
    pixels = np.clip(
        np.rint(1 + 253 * (crop.astype(float) - lo) / (hi - lo)), 1, 254
    ).astype("uint8")
    pixels[~inside] = 0
    return pixels


def main():
    provenance = json.loads(
        Path(__file__).with_name("provenance.json").read_text("utf8")
    )
    lock = json.loads(Path(__file__).with_name("freeze.json").read_text())
    for relative, sha in lock.items():
        assert digest(ROOT / relative) == sha, relative
    rows = provenance["upstream_sources"]
    assets = ROOT / "environment/assets"
    assert set(rows) == {"q"} | {f"c{i:02}" for i in range(1, 52)}
    assert len({r["uri"] for r in rows.values()}) == 52
    assert len({r["rrdp_row_id"] for r in rows.values()}) == 52
    audit = json.loads(
        Path(__file__).with_name("eligibility_audit.json").read_text("utf8")
    )
    entries = audit["rows"]
    assert len(entries) == len({(e["table"], e["record"]) for e in entries}) == 3192
    if len(sys.argv) > 1 and (Path(sys.argv[1]) / "tab5.csv").exists():
        source = []
        for name, sha in audit["rules"]["tables"].items():
            table = Path(sys.argv[1]) / name
            assert digest(table) == sha
            with table.open(encoding="utf8", newline="") as f:
                for n, row in enumerate(csv.reader(f), 1):
                    if len(row) > 10 and row[10] == provenance["ground_truth_citation"][
                        "type"
                    ].replace("https:", "http:"):
                        source.append((name, n, row[1], row[8], row[11:13], row[13]))
        assert source == [
            (e["table"], e["record"], e["id"], e["uri"], e["dies"], e["editor"])
            for e in entries
        ]
    eligible = []
    for e in entries:
        ok = urlparse(e["uri"]).netloc in ("numismatics.org", "nnc.dnb.nl")
        assert ok == e["included"] == bool(e["label"])
        assert e["reason"] == (
            "eligible"
            if ok
            else "outside ANS/DNB URI hosts" if e["uri"] else "missing canonical URI"
        )
        if ok:
            r = rows[e["label"]]
            assert e["editor"] == "rschaefer" and all(e["dies"])
            assert e["uri"] == r["uri"] and e["id"] == r["rrdp_row_id"]
            assert e["dies"] == [r["obverse_die"], r["reverse_die"]]
            eligible.append(e["uri"])
    assert sorted(eligible) == sorted(r["uri"] for r in rows.values())
    assert rows["q"]["accession"] == "RO-00801"
    rng = random.Random(361001)
    order = sorted(set(eligible) - {rows["q"]["uri"]})
    rng.shuffle(order)
    assert order == [rows[f"c{i:02}"]["uri"] for i in range(1, 52)]
    truth = {}
    for side in ("obverse_die", "reverse_die"):
        matches = [
            k for k, r in rows.items() if k != "q" and r[side] == rows["q"][side]
        ]
        assert len(matches) == 1
        truth[side.split("_")[0] + "_match"] = matches[0]
    assert len(set(truth.values())) == 2
    assert truth == json.loads((ROOT / "tests/expected.json").read_text())
    assert len(list(assets.iterdir())) == 104
    for key, row in rows.items():
        if len(sys.argv) > 1:
            folder = Path(sys.argv[1])
            xml = folder / (row["accession"] + ".xml")
            if row["collection"] == "ANS" and xml.exists():
                assert digest(xml) == row["rights_record_sha256"]
                assert "Public Domain Mark" in xml.read_text("utf8")
            if row["collection"] == "NNC" and (folder / "NNC_rights.html").exists():
                assert (
                    digest(folder / "NNC_rights.html")
                    == provenance["license"]["NNC_policy_sha256"]
                )
        for side in ("obv", "rev"):
            spec = row["photos"][side]
            assert spec["ccw_degrees"] == rng.uniform(0, 360)
            p = assets / f"{key}_{side}.png"
            assert digest(p) == spec["output_sha256"]
            buf = p.read_bytes()
            assert len(buf) == 216170 and buf[24:26] == bytes([8, 0])
            pos = 8
            kinds = []
            while pos < len(buf):
                kinds.append(buf[pos + 4 : pos + 8])
                pos += 12 + int.from_bytes(buf[pos : pos + 4], "big")
            assert pos == len(buf) and set(kinds) == {b"IHDR", b"IDAT", b"IEND"}
            x = cv.imread(str(p), 0)
            assert x.shape == (464, 464)
            if len(sys.argv) > 1:
                raw = Path(sys.argv[1]) / spec["url"].split("/")[-1]
                assert digest(raw) == provenance["raw_sha256"][raw.name]
                assert np.array_equal(replay(raw, spec), x), p
    print("3192 rows, 52 distinct objects, 104 metadata-free grayscale PNGs verified")
    if len(sys.argv) > 1:
        print("All 104 source photographs reproduced the distributed pixels.")


if __name__ == "__main__":
    main()
