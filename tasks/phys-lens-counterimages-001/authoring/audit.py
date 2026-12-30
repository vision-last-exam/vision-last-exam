"""Offline catalog audit. Optionally compare original FITS mosaics and the paper."""

import argparse
import json
import re
from hashlib import sha256
from pathlib import Path
from urllib.parse import urlsplit

import cv2
import numpy as np
from astropy.io import fits
from astropy.wcs import WCS
from scipy.spatial.distance import pdist

ROOT = Path(__file__).resolve().parents[1]
META = json.loads((ROOT / "authoring/provenance.json").read_text())
D = META["design"]


def verify_paper(pdf):
    import fitz

    with fitz.open(pdf) as doc:
        text = "\n".join(p.get_text() for p in doc)
    rows = re.findall(r"^\s*(1\.\d+\.\d+)\s+(177\.\d+)\s+(22\.\d+)", text, re.M)
    by_id = {key: [float(a), float(b)] for key, a, b in rows}
    for key, pos in META["sky_deg"].items():
        assert by_id.get(key) == pos, (key, by_id.get(key), pos)
    print("Checked", len(META["sky_deg"]), "sky positions against supplied PDF.")


def sky_to_task():
    fields = META["fields"]
    coords = META["sky_deg"]
    projections = []
    for field in fields.values():
        h = fits.Header(field["header"])
        h["CTYPE1"], h["CTYPE2"] = "RA---TAN", "DEC--TAN"
        raw = WCS(h).all_world2pix(list(coords.values()), 0)
        # The specified vertical flip and clockwise rotation transpose the array.
        assert D["rotation"] == 3
        projections.append((raw - [D["x"], D["y"]])[:, ::-1])
    np.testing.assert_allclose(projections[0], projections[1], rtol=0, atol=1e-7)
    np.testing.assert_allclose(projections[0], projections[2], rtol=0, atol=1e-7)
    assert np.all((projections[0] >= 0) & (projections[0] <= D["side"] - 1))
    return dict(zip(coords.keys(), projections[0]))


def catalog():
    pos = sky_to_task()
    labels = D["ids"]
    prompt = (ROOT / "instruction.md").read_text(encoding="utf-8")
    seeds = re.findall(r"^ *(\d{1,2}) +(\d+) +(\d+)$", prompt, re.M)
    assert len(seeds) == len(labels) == 13 and len(pos) == 46
    assert sorted(labels) == [2, 3, 4, 5, 13, 14, 16, 17, 19, 20, 21, 22, 23]
    known = D["seed_views"]
    assert len(known) == 13 and [known.count(v) for v in "ABC"] == [4, 4, 5]
    import sys

    sys.path.insert(0, str(ROOT / "solution"))
    import invert

    assigned = invert.groups()
    for i, (k, v) in enumerate(zip(labels, known)):
        view = "ABC".index(v)
        x, y = np.rint(pos[f"1.{k}.{view+1}"]).astype(int)
        assert seeds[i] == (str(i + 1), str(x), str(y))
        assert i in assigned[view] and tuple(invert.SEEDS[i]) == (x, y)
    assert D["omit"] == {"B": [21]} and known[labels.index(21)] != "B"
    assert f"except ID {labels.index(21)+1} in B" in prompt
    assert invert.SKIP == labels.index(21)
    truth = {}
    for j, view in enumerate("ABCDE", 1):
        truth[view] = [
            [i + 1, *pos[f"1.{k}.{j}"]]
            for i, k in enumerate(labels)
            if known[i] != view and f"1.{k}.{j}" in pos
        ]
    assert list(map(len, truth.values())) == [9, 8, 8, 3, 5]
    assert len(set(r[0] for k in "DE" for r in truth[k])) == 8
    for v in "ABC":
        assert not any(known[i - 1] == v for i, x, y in truth[v])
    assert not any(i == labels.index(21) + 1 for i, x, y in truth["B"])
    stored = json.loads((ROOT / "tests/gt.json").read_text())
    assert truth.keys() == stored.keys()
    err = max(np.abs(np.array(v) - stored[k]).max() for k, v in truth.items())
    assert err < 1e-6
    targets = np.concatenate(list(truth.values()))[:, 1:]
    sep = pdist(targets).min()
    assert sep > 2 * D["tolerance"]
    print(f"13 seeds, 33 targets. Max WCS discrepancy {err:.3g} px.")
    print(
        f"Closest two target centers {sep:.3f} px. All 46 positions {pdist(list(pos.values())).min():.3f} px."
    )
    return truth


def png_chunks(blob):
    assert blob[:8] == b"\x89PNG\r\n\x1a\n"
    p = 8
    chunks = set()
    while p < len(blob):
        length = int.from_bytes(blob[p : p + 4], "big")
        chunks.add(blob[p + 4 : p + 8])
        p += length + 12
    assert p == len(blob) and chunks == {b"IHDR", b"IDAT", b"IEND"}


def check_bands(originals, write_to):
    for band, entry in META["fields"].items():
        if band != "606":
            continue
        filename = "field.png"
        blob = (ROOT / "environment/assets" / filename).read_bytes()
        assert sha256(blob).hexdigest() == entry["png_sha256"]
        png_chunks(blob)
        img = cv2.imdecode(np.frombuffer(blob, np.uint8), cv2.IMREAD_UNCHANGED)
        assert img.dtype == np.uint16 and img.shape == (1024, 1024)
        print(
            f"{filename}: {len(blob)} bytes, range [{img.min()}, {img.max()}], pixel-only PNG."
        )
        if not originals:
            continue
        path = originals / Path(urlsplit(entry["url"]).path).name
        x, y, size = D["x"], D["y"], D["side"]
        with fits.open(path, memmap=True) as hdus:
            hdu = hdus[0]
            assert hdu.fileinfo()["datLoc"] == entry["offset"]
            assert hdu.header["BUNIT"].strip().upper() == "ELECTRONS/S"
            assert (hdu.header["CTYPE1"], hdu.header["CTYPE2"]) == (
                "RA---TAN",
                "DEC--TAN",
            )
            for k, value in entry["header"].items():
                assert hdu.header[k] == value
            region = hdu.section[y : y + size, x : x + size].copy()
        assert (
            sha256(region.astype(">f4").tobytes()).hexdigest() == entry["data_sha256"]
        )
        packed = np.rint(16500 + 7100 * np.arcsinh(region.T.astype(float) / 0.004))
        assert np.isfinite(packed).all() and packed.min() >= 0 and packed.max() <= 65535
        np.testing.assert_array_equal(packed, img)
        print(f"{filename} matches the FITS section exactly after encoding.")
        if write_to:
            write_to.mkdir(exist_ok=True, parents=True)
            ok, data = cv2.imencode(".png", packed.astype(np.uint16))
            assert ok
            with (write_to / filename).open("xb") as fp:
                fp.write(data.tobytes())


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--fits-dir", type=Path, help="local original FITS directory")
    parser.add_argument(
        "--write-to", type=Path, help="rebuild PNGs from FITS to an empty directory"
    )
    parser.add_argument("--paper", type=Path, help="local Treu et al. PDF (PyMuPDF)")
    args = parser.parse_args()
    if args.write_to and not args.fits_dir:
        parser.error("--write-to requires --fits-dir")
    if args.paper:
        verify_paper(args.paper)
    catalog()
    check_bands(args.fits_dir, args.write_to)
