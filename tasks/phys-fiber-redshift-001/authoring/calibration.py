"""Audit image-derived geometry against the DESI exposure PSF model (author only)."""
from pathlib import Path
import hashlib
import json
import sys

from astropy.io import fits
import numpy as np
import requests

sys.dont_write_bytecode = True
from build import ROOT, URL, BUNDLES, source

sys.path.insert(0, str(ROOT / "solution"))
import invert as inv

HASH = {
    "b": "7d3f17689cb164be57ce1b9e3c2112c3e233dea883f33629ae33598e452de25a",
    "r": "802e1eb2ac15a33b35a939b53265980cde3dedaea1521f4bd0031e3096ab03d0",
    "z": "63f8c7c8794b9850489dc14b5261bcb143de962c9d8040de79c93372f62c0ba7",
}


def model(cache, arm):
    name = f"psf-{arm}0-00087599.fits"
    p = cache / name
    if not p.exists():
        data = requests.get(URL + "exposures/20210507/00087599/" + name, timeout=60)
        data.raise_for_status()
        assert hashlib.sha256(data.content).hexdigest() == HASH[arm]
        p.write_bytes(data.content)
    assert hashlib.sha256(p.read_bytes()).hexdigest() == HASH[arm]
    with fits.open(p) as hdus:
        hdr = hdus["XTRACE"].header
        wave = np.linspace(hdr["WAVEMIN"], hdr["WAVEMAX"], 8193)
        u = np.linspace(-1., 1., len(wave))
        xmodel, ymodel = (np.polynomial.legendre.legval(u, hdus[k].data.T)
                          for k in ("XTRACE", "YTRACE"))
    return xmodel, ymodel, wave


def audit(cache, arm):
    xmodel, ymodel, wave = model(cache, arm)
    for f, first in zip("ABCD", [0, 475, 50, 425]):
        center = BUNDLES[first]["br".index(arm)]
        if arm == "b":
            arc = inv.read(ROOT / "environment/assets", f, arm, "arc")
        else:
            # Recreate the original calibration crop; red CCD coordinates
            # deliberately do not accompany the anonymous red export.
            if f == "A":
                detector = source(cache, "r39")
            crop = detector[:, center-108:center+108].astype(float)
            arc = 8 * np.sinh(np.rint(4000 * np.arcsinh(crop / 8)) / 4000)
        x, lam = inv.calibration(arc, arm)
        y = np.arange(len(arc))
        use = (lam >= (3650 if arm == "b" else 5710)) & (lam < (5710 if arm == "b" else 7500))
        xx = np.array([np.interp(y, ymodel[i], xmodel[i]) for i in range(first, first+25)])
        ww = np.array([np.interp(y, ymodel[i], wave) for i in range(first, first+25)])
        dx = abs(x - xx + center - 108)[use]
        dl = abs(lam - ww)[use]
        slope = np.gradient(lam, axis=1)[use]
        span = np.ptp(x, axis=1)
        # Empirical wavelength assigned by the science calibration to the center of
        # each lamp spot. This also audits the rounded lamp list in the question.
        shift = np.interp(inv.ARCS[arm], lam[12], ww[12]) - inv.ARCS[arm]
        print(f, arm, f"max |dx|={dx.max():.3f}px |dl|={dl.max():.3f}A",
              f"scale={slope.min():.3f}..{slope.max():.3f}A/px",
              f"max bend={span.max():.2f}px",
              f"center-fiber max lamp offset={abs(shift).max():.3f}A")


def held_out(cache):
    # Corroborate gas-line solutions with photons never supplied to the solver.
    xmodel, ymodel, wave = model(cache, "z")
    im = source(cache, "z99")
    grid = np.arange(7500., 9600., 0.5)
    gt = json.loads((ROOT / "tests/gt.json").read_text())
    blue, red = inv.channels(ROOT / "environment/assets")
    y = np.arange(len(im))
    for f, first in zip("ABCD", [0, 475, 50, 425]):
        traces = []
        for i in range(first, first + 25):
            x = np.interp(y, ymodel[i], xmodel[i])
            ww = np.interp(y, ymodel[i], wave)
            xx = np.rint(x).astype(int)[:, None] + np.arange(-2, 3)
            signal = im[y[:, None], xx].sum(1)
            traces.append(np.interp(grid, ww, signal))
        residual = traces - inv.smooth(traces, 40, axis=1)
        residual -= np.median(residual, axis=0)
        for k in BUNDLES[first][2]:
            key = f"{f}{k:02d}"
            slot, z = gt[key]
            observed = np.r_[blue[inv.TARGETS.index(key)], red[slot-1]]
            if inv.score(observed, "emission").max() <= inv.score(observed, "absorption").max():
                continue
            expected = (1 + z) * 6564.6 / .99994
            if not grid[0] + 10 < expected < grid[-1] - 10:
                continue
            zsignal = inv.smooth(residual[k], 3)
            near = np.abs(grid - expected) <= 4
            scale = np.median(np.abs(zsignal[np.abs(grid - expected) < 180])) / .6745
            peak = np.argmax(zsignal[near])
            print(key, f"held-out H-alpha offset={grid[near][peak]-expected:+.2f}A",
                  f"peak/local robust scale={zsignal[near][peak]/scale:.1f}")


if __name__ == "__main__":
    path = Path(sys.argv[1])
    path.mkdir(parents=True, exist_ok=True)
    for band in "br":
        audit(path, band)
    held_out(path)
