"""Rebuild the four assets from CANUCS DR1. Run with a cache directory argument."""

import hashlib
import json
from pathlib import Path
import sys
from urllib.request import urlretrieve

import numpy as np
from astropy.io import fits
from astropy.wcs import WCS
from PIL import Image
from scipy.ndimage import affine_transform, gaussian_filter

HERE = Path(__file__).resolve().parent
ASSETS = HERE.parent / "environment" / "assets"
CENTER = np.array([5670.0, 6700.0])
ORIGIN = 1023.5
ANGLE = 201.0
C, S = np.cos(np.deg2rad(ANGLE)), np.sin(np.deg2rad(ANGLE))
R = np.array([[C, -S], [-S, -C]])
BANDS = ["150", "200", "444"]
BASE = "https://archive.stsci.edu/hlsps/canucs/dr1/macs0416/"
SCIENCE = [f"hlsp_canucs_jwst_nircam_macs0416-clu-40mas_f{b}w_v1_sci.fits.gz" for b in BANDS]
PREFIX = "hlsp_canucs_jwst-hst_multi_macs0416-"
GOLD = PREFIX + "allmultim-cat_multi_v1_model.txt"
CAT = PREFIX + "clu_multi_v1_photometry-cat.fits.gz"
DPL = [PREFIX + f"dpl{i}-dlsds1-best-50mas_multi_v1_model.fits.gz" for i in (1, 2)]
REFS = [GOLD, *DPL, PREFIX + "lenstool-readme_multi_v1_model.txt"]
URLS = {n: BASE + "clu/" + n for n in SCIENCE + [CAT]}
URLS.update({n: BASE + "model/" + n for n in REFS})
URLS["van.pdf"] = "https://sfera.unife.it/bitstream/11392/2470503/2/aa39466-20.pdf"


def project(xy):
    return (xy - CENTER) @ R.T + ORIGIN


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def fetch(cache, names):
    meta = json.loads((HERE / "provenance.json").read_text(encoding="utf8"))
    cache.mkdir(exist_ok=True, parents=True)
    for name in names:
        path = cache / name
        if not path.exists():
            urlretrieve(URLS[name], path)
        assert digest(path) == meta["raw_sha256"][name]
    return meta


def render(cache):
    ASSETS.mkdir(exist_ok=True, parents=True)
    mat = R.T[::-1, ::-1]
    offset = CENTER[::-1] - mat @ np.full(2, ORIGIN)

    def rotate(data):
        return affine_transform(
            data, mat, offset, output_shape=(2048, 2048), order=1, output=np.float64, cval=np.nan
        )

    planes = []
    for i, name in enumerate(SCIENCE, 1):
        data, hdr = fits.getdata(cache / name, header=True)
        assert hdr["PHOTFNU"] == 1.0e-9 and hdr["LICENSE"] == "CC BY 4.0"
        if i == 1:
            ref = WCS(hdr)
        assert WCS(hdr).wcs.compare(ref.wcs, cmp=1, tolerance=1.0e-10)
        # Reject any output sample with incomplete coverage.
        weight = rotate((data != 0).astype(np.uint8))
        assert np.min(weight) > 0.999999
        field = rotate(data) / weight
        code = np.rint(32768 + 2500 * np.arcsinh(field / 0.08))
        assert np.isfinite(code).all() and code.min() >= 0 and code.max() <= 65535
        Image.fromarray(code.astype("uint16")).save(ASSETS / f"{i:02d}.png")
        print(
            name, int(code.min()), int(code.max()), "partial coverage", (weight < 0.99999).sum()
        )
        planes.append(field.astype("f"))
        del data
    rgb = np.stack(planes[::-1], axis=2)
    rgb = 22 + 29 * np.arcsinh(gaussian_filter(rgb, (1.5, 1.5, 0)) / 0.105)
    Image.fromarray(np.rint(rgb.clip(0, 255)).astype("uint8")).save(ASSETS / "overview.png")


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    metadata = fetch(folder, SCIENCE)
    render(folder)
    for n, h in metadata["asset_sha256"].items():
        assert digest(ASSETS / n) == h
