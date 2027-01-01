"""Regenerate the detector crops and Redrock truth from pinned DESI DR1 byte ranges."""
import hashlib
import json
from pathlib import Path
import random
import sys
import zlib

from astropy.io import fits
import numpy as np
from PIL import Image
import requests
from scipy.ndimage import median_filter


ROOT = Path(__file__).resolve().parents[1]
URL = "https://data.desi.lbl.gov/public/dr1/spectro/redux/iron/"
CAT = "tiles/cumulative/497/20210507/redrock-0-497-thru20210507.fits"
HASHES = {
    "b39": "2cce1ab9902bec03e3dc283bf879969ba15d3876e9e73f626b5b639143ed3066",
    "r39": "f3cdffd08abc3d1b1727d425ef8f7de68e74764ffc3b474478f512f292b46334",
    "b99": "0cc9efe648721cd8a2ed997803e46e61feff9a8ca49a0790bc12a5c208a9110d",
    "r99": "975a1860715b9d44ae9bfb607fdb1c2b277d689af57ca2a761c55b663ee2eb79",
    "z99": "5255235a9960859229a3819ddc1b05681b09c0cefa6e838be4f222318237d917",
    "cat": "22fddb3d3772c22437462e2ca65f9ad9338c2aa99356ff1c3f0a46e893dc75af",
}
# Original first fiber, x center of each 216-column crop, selected within-bundle offsets.
BUNDLES = {
    0: (216, 204, [3, 4, 5, 14, 19, 22]),
    50: (603, 591, [5, 7, 12, 18, 22]),
    425: (3475, 3475, [0, 1, 5, 13, 19]),
    475: (3860, 3860, [6, 9, 10, 12, 16, 20, 21, 22]),
}


def source(cache, key):
    if key == "cat":
        rel, size = CAT, 475200
    else:
        arm, exp = key[0], "000875" + key[1:]
        rel = f"preproc/20210507/{exp}/preproc-{arm}0-{exp}.fits.gz"
        size = 59000000 if exp.endswith("39") else 68000000
    p = cache / Path(rel).name
    print(URL + rel, size, HASHES[key])
    if not p.exists():
        with requests.get(URL + rel, headers={"Range": f"bytes=0-{size-1}"},
                          stream=True, timeout=180) as response:
            response.raise_for_status()
            raw = response.raw.read(size)
        assert hashlib.sha256(raw).hexdigest() == HASHES[key]
        p.write_bytes(raw)
    with p.open("rb") as f:
        data = f.read(size)
    assert hashlib.sha256(data).hexdigest() == HASHES[key]
    if key == "cat":
        return p
    # A prefix is enough: only the first 3840 rows of the primary HDU are needed.
    buf = zlib.decompressobj(31).decompress(data)
    end = next(i for i in range(0, len(buf), 80) if buf[i:i+8] == b"END     ")
    hdr = fits.Header.fromstring(buf[:end+80])
    assert hdr["BITPIX"] == -32 and hdr["NAXIS2"] >= 3840
    width = hdr["NAXIS1"]
    return np.frombuffer(buf, ">f4", 3840 * width, len(hdr.tostring())).reshape(3840, width)


def red_strips(arc, sky):
    # Only camera geometry is shared with the solver, never the galaxy fit.
    sys.path.insert(0, str(ROOT / "solution"))
    from invert import calibration
    x, wave = calibration(arc, "r")
    grid = np.arange(5710., 7500., 0.5)
    assert wave[:, 0].max() < grid[0] and wave[:, -1].min() > grid[-1]
    local = median_filter(sky, size=(5, 3))
    corrected = np.where(sky > 2.5 * np.maximum(local, 0) + 24, local, sky)
    columns = np.rint(x).astype(int)[:, :, None] + np.arange(-3, 4)
    assert columns.min() >= 0 and columns.max() < sky.shape[1]
    px = corrected[np.arange(len(sky))[:, None], columns]
    slices = np.array([[np.interp(grid, w, line) for w, line in zip(wave, traces)]
                       for traces in px.transpose(2, 0, 1)])
    # The sky reference uses all 25 traces, including non-target fibers.
    return (slices - np.median(slices, axis=1, keepdims=True)).transpose(1, 2, 0)


def build(cache):
    cache.mkdir(parents=True, exist_ok=True)
    assets = ROOT / "environment/assets"
    assets.mkdir(parents=True, exist_ok=True)
    ids = list(BUNDLES)
    rng = random.Random(190378)
    rng.shuffle(ids)
    fields = dict(zip("ABCD", ids))
    print("First fibers:", fields)
    red = {}
    for key in ("b39", "b99", "r39", "r99"):
        data = source(cache, key)
        arm = key[0]
        kind = "arc" if key.endswith("39") else "sky"
        for name, first in fields.items():
            x = BUNDLES[first]["br".index(arm)]
            crop = data[:, x-108:x+108].astype("f8")
            assert crop.shape == (3840, 216) and np.isfinite(crop).all()
            # Keep both read-noise structure and bright lamp lines.
            code = 24576 + 4000 * np.arcsinh(crop / 8)
            assert code.min() > 0 and code.max() < 65535
            if arm == "r":
                red[name, kind] = 8 * np.sinh((np.rint(code) - 24576) / 4000)
                continue
            out = assets / f"{name}_{arm}_{kind}.png"
            Image.fromarray(np.rint(code).astype(np.uint16)).save(out)
            print(out.name, hashlib.sha256(out.read_bytes()).hexdigest(),
                  out.stat().st_size, "clipped", np.count_nonzero(code < 0))
    with fits.open(source(cache, "cat")) as hdus:
        z, fmap = hdus["REDSHIFTS"].data, hdus["FIBERMAP"].data
        samples = [(name, k, first + k) for name, first in fields.items()
                   for k in BUNDLES[first][2]]
        rng.shuffle(samples)
        order = list(range(1, len(samples)+1))
        random.Random(0x302C97F5F7392D4EE241FD91414EADE0).shuffle(order)
        bank = {name: red_strips(red[name, "arc"], red[name, "sky"]) for name in fields}
        slit = np.empty((3580, 7 * len(samples)))
        truth = {}
        for slot, (name, k, fiber) in zip(order, samples, strict=True):
            obj, = fmap[fmap["FIBER"] == fiber]
            r, = z[z["TARGETID"] == obj["TARGETID"]]
            exp, = hdus["EXP_FIBERMAP"].data[hdus["EXP_FIBERMAP"].data["FIBER"] == fiber]
            assert exp["EXPID"] == 87599 and exp["TARGETID"] == r["TARGETID"]
            assert obj["COADD_FIBERSTATUS"] == 0 and r["ZWARN"] == 0
            assert r["SPECTYPE"] == "GALAXY" and r["DELTACHI2"] > 100
            label = f"{name}{k:02d}"
            slit[:, 7*(slot-1):7*slot] = bank[name][k]
            truth[label] = [slot, float(r["Z"])]
            print(label, fiber, r["TARGETID"], r["Z"], r["ZERR"], r["DELTACHI2"])
        assert len(truth) == 24 and min(np.diff(sorted(z for _, z in truth.values()))) > 0.0012
        codes = 24576 + 4000 * np.arcsinh(slit / 8)
        assert codes.min() > 0 and codes.max() < 65535
        Image.fromarray(np.rint(codes).astype(np.uint16)).save(assets/"red.png")
        # When upgrading an old local copy, remove only superseded generated exports.
        for name in fields:
            for kind in ("arc", "sky"):
                (assets/f"{name}_r_{kind}.png").unlink(missing_ok=True)
        (ROOT / "tests").mkdir(exist_ok=True)
        (ROOT / "tests/gt.json").write_text(json.dumps(truth, indent=2) + "\n")


if __name__ == "__main__":
    build(Path(sys.argv[1]))
