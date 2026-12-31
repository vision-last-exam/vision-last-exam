"""Recover the wavelength surface from lamp spots; search stellar and gas line systems."""
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter1d as smooth, median_filter
from scipy.signal import find_peaks
from scipy.optimize import linear_sum_assignment


TARGETS = ("A03 D01 D05 B21 B12 D00 A04 A22 A14 C05 A05 B20 "
           "C22 A19 B09 C12 C07 B16 B22 D13 C18 B06 D19 B10").split()
ARCS = {
    "b": [3651.2, 4047.8, 4359.5, 4679.5, 4801.3, 5087.2, 5462.3, 5771.3],
    "r": [5792.3, 5854.1, 5946.5, 6031.6, 6144.8, 6268.3, 6404.1, 6508.4,
          6600.8, 6680.1, 6718.9, 6931.4, 7034.4, 7175.9, 7247.2, 7386.1, 7441.0],
}
WAVE = np.arange(3650., 7500., 0.5)
Z = np.linspace(0.02, 0.53, 10201)


def read(assets, field, arm, kind):
    with Image.open(assets / f"{field}_{arm}_{kind}.png") as im:
        return 8 * np.sinh((np.asarray(im, float) - 24576) / 4000)


def spots(im, row, radius):
    # A run of 25 equally spaced bright spots; ignore fragments of adjacent bundles.
    lo = round(row) - radius
    band = im[lo:lo + 2*radius+1]
    profile = band.max(axis=0)
    p = find_peaks(profile, height=0.3 * np.percentile(profile, 90), distance=5)[0]
    groups = np.split(p, np.where(np.diff(p) > 11)[0]+1)
    cols = max(groups, key=len)
    assert len(cols) == 25, (row, cols)
    centers = []
    for x in cols:
        y = lo + band[:, x].argmax()
        window = im[y-4:y+5, x-3:x+4]
        mass = np.maximum(window - np.median(window[[0, -1]]), 0)
        mass /= mass.sum()
        centers.append([x + mass.sum(0) @ np.arange(-3, 4),
                        y + mass.sum(1) @ np.arange(-4, 5)])
    # Reject local detector defects that overpower the actual lamp spot.
    centers = np.array(centers)
    idx = np.arange(25)
    for column in centers.T:
        trend = np.polyval(np.polyfit(idx, column, 2), idx)
        keep = np.abs(column - trend) < 0.8
        column[~keep] = np.polyval(np.polyfit(idx[keep], column[keep], 2), idx[~keep])
    return centers


def calibration(arc, arm):
    lines = np.array(ARCS[arm])
    if arm == "b":
        ref, linear, curve, center = 4359.5, 1.654, 0.000044, 1346
    else:
        ref, linear, curve, center = 7034.4, 1.930, 0.000067, 2698
    anchor = spots(arc, center, 41)
    delta = lines - ref
    rows = np.median(anchor[:, 1]) + delta * (linear + curve * delta)
    xy = np.array([spots(arc, r, 18 if arm == "r" else 15) for r in rows])
    detector = np.arange(len(arc))
    result = []
    for fiber in xy.transpose(1, 0, 2):
        x, y = fiber.T
        trace = np.polynomial.Polynomial.fit(y, x, 5)
        dispersion = np.polynomial.Polynomial.fit(y, lines, 4)
        result.append([trace(detector), dispersion(detector)])
    return np.array(result).transpose(1, 0, 2)


def extract(assets, field, arm, mode="full"):
    arc, im = (read(assets, field, arm, k) for k in ("arc", "sky"))
    x, wave = calibration(arc, arm)
    if mode == "straight":
        x[:] = x[:, 1500, None]
    if mode == "linear":
        wave[:] = np.linspace(wave[12, 0], wave[12, -1], len(im))
    if mode != "unmasked":
        # A spectrograph spot is spread in both dimensions. Reject sharp particle hits
        # (often oblique multi-fiber streaks) before they ring in continuum subtraction.
        local = median_filter(im, size=(5, 3))
        high = im > 2.5 * np.maximum(local, 0) + 24
        im[high] = local[high]
    # Matched cross-dispersion extraction, with an aperture narrower than the pitch.
    xx = np.rint(x).astype(int)[:, :, None] + np.arange(-3, 4)
    pixels = im[np.arange(len(im))[:, None], xx]
    weights = np.exp(-0.5 * ((xx-x[:, :, None])/1.25)**2)
    flux = (pixels * weights).sum(2) / (weights**2).sum(2)
    rectified = np.array([np.interp(WAVE, w, f) for w, f in zip(wave, flux)])
    continuum = smooth(rectified, 42, axis=1)
    residual = rectified - continuum
    if mode != "raw":
        residual -= np.median(residual, axis=0)
    # Local scale on each trace, then suppress wavelengths with strong common residuals.
    scale = smooth(np.abs(residual), 90, axis=1) + 1
    norm = residual / scale
    if mode != "raw":
        norm /= np.maximum(1, smooth(np.median(np.abs(norm), axis=0), 2))
    if mode != "unmasked":
        norm = np.clip(norm, -5, 7)
    return norm


def channels(assets, width=1.25):
    groups = {f: extract(assets, f, "b") for f in "ABCD"}
    blue = np.stack([groups[k[0]][int(k[1:]), WAVE < 5710] for k in TARGETS])
    with Image.open(assets / "red.png") as im:
        codes = np.asarray(im, float).reshape(3580, 24, 7)
    weights = np.exp(-0.5 * (np.arange(-3, 4) / width)**2)
    flux = (8 * np.sinh((codes - 24576) / 4000) @ weights).T / (weights @ weights)
    residual = flux - smooth(flux, 42, axis=1)
    norm = residual / (smooth(abs(residual), 90, axis=1) + 1)
    norm /= np.maximum(1, smooth(np.median(abs(norm), axis=0), 2))
    return blue, np.clip(norm, -5, 7)


# Rest wavelengths (vacuum Angstroms) and relative weights of narrow and broad features.
GAS = [
    ([3727.1, 3729.9, 4341.7, 4862.7, 4960.3, 5008.2, 6549.9, 6564.6, 6585.3,
      6718.3, 6732.7], [1, 1, .3, .7, .5, 1.4, .35, 1.8, .9, .5, .4]),
    ([3727.1, 3729.9, 4341.7, 4862.7, 4960.3, 5008.2], [.5, .5, .3, .6, .6, 1.8]),
]
STARS = [
    ([3934.8, 3969.6, 4102.9, 4305, 4341.7, 4862.7, 5168.8, 5174.1, 5185, 5271,
      5891.6, 5897.6], [1.7, 1.5, .45, 1., .55, .6, .55, .6, .7, .4, .8, .7]),
]


def score(data, mode="full"):
    trials = []
    for family, sign, width in [(GAS, 1, 2.6), (STARS, -1, 7)]:
        if mode == "emission" and sign < 0:
            continue
        if mode == "absorption" and sign > 0:
            continue
        filt = smooth(data, width) - smooth(data, 26)
        valid = np.ones(len(WAVE), bool)
        if mode == "blue":
            valid = WAVE < 5710
        if mode == "red":
            valid = WAVE >= 5710
        filt /= np.median(np.abs(filt[valid])) / .6745
        for lines, weights in family:
            line = np.array(lines)[:, None] * ((1 + Z) / .999940)
            values = sign * np.interp(line, WAVE, filt, left=0, right=0)
            w = np.array(weights)[:, None] * (line < WAVE[valid][-1]) * (line >= WAVE[valid][0])
            contribution = np.clip(values, -4, 6) * w
            # An isolated bright pixel or sky residual can mimic [O III] by itself.
            support = contribution.sum(0)
            if sign > 0:
                support -= 0.45 * contribution.max(0)
            support /= np.maximum(np.sqrt((w*w).sum(0)), 1e-9)
            trials.append(support)
    return np.max(trials, axis=0)


def match(blue, red):
    merit = np.empty((len(blue), len(red)))
    shifts = np.empty_like(merit)
    for i, b in enumerate(blue):
        for j, r in enumerate(red):
            profile = score(np.concatenate((b, r)))
            k = profile.argmax()
            merit[i, j], shifts[i, j] = profile[k], Z[k]
    _, slots = linear_sum_assignment(-merit)
    return slots, shifts, merit


def solve(workspace):
    slots, shifts, _ = match(*channels(workspace / "assets"))
    answer = {k: [int(j)+1, float(shifts[i, j])]
              for i, (k, j) in enumerate(zip(TARGETS, slots, strict=True))}
    (workspace / "answer.json").write_text(json.dumps(answer) + "\n")


if __name__ == "__main__":
    solve(Path(sys.argv[1]))
