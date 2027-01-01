#!/usr/bin/env bash
set -euo pipefail
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
"${VLE_PYTHON:-python3}" -I - --assets "$workspace/assets" --output "$workspace/answer.json" <<'PYTHON'
"""Blind continuous plate registration and open-set CMOS transit photometry."""
import argparse
from itertools import combinations
import json
from pathlib import Path

import cv2
import numpy as np
from scipy.ndimage import map_coordinates, spline_filter
from scipy.optimize import least_squares, linear_sum_assignment
from scipy.spatial import cKDTree
from scipy.stats import median_abs_deviation

cv2.setNumThreads(1)
Y, X = np.mgrid[:32, :32] - 15.5
GRID = np.stack([X, Y], axis=-1)
D4 = np.array([np.linalg.matrix_power([[0, -1], [1, 0]], k) @ np.diag([sign, 1])
               for sign in (1, -1) for k in range(4)])


def rotation(angle):
    a = np.deg2rad(angle)
    return np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]])


def load(folder, rows, correct=True):
    images, gains = [], []
    for row in rows:
        raw = cv2.imread(str(folder / row['frame']), -1)
        tiles = raw.reshape(4, 5, 32, 5, 32).transpose(0, 1, 3, 2, 4).reshape(4, 25, 32, 32)
        repeat = tiles[3, :, 0, 0] == 0
        if repeat.any():
            tiles[1:, repeat] = prev[1:, repeat]
        prev = tiles
        light, bias, dark, response = tiles.astype(float)
        image = light - (3*dark - 2*bias)/8
        gains.append(response.mean(axis=(1, 2)))
        if correct:
            image /= response/40000
        med = np.stack([cv2.medianBlur(tile.astype('f'), 3) for tile in image])
        bad = (dark-bias > 104) | ((image-med > 180) & (image > 1.7*med))
        images.append(np.where(bad, med, image))
    jumps = np.median(abs(np.diff(gains, axis=0)), axis=1)
    cuts = np.sort(np.argsort(jumps)[-5:]) + 1
    return np.stack(images), np.split(np.arange(len(rows)), cuts)


def detections(im):
    smooth = cv2.GaussianBlur(im, (5, 5), .65)
    y, x = np.where(smooth == cv2.dilate(smooth, np.ones((9, 9), 'uint8')))
    peaks = np.argsort(-smooth[y, x])[:38]
    dy, dx = np.mgrid[-5:6, -5:6]
    points = []
    for i, j in zip(x[peaks], y[peaks]):
        cut = im[j-5:j+6, i-5:i+6]
        b = np.median(cut)
        w = (cut - b) * (dx**2 + dy**2 <= 24)
        points.append([i + (w*dx).sum()/w.sum(), j + (w*dy).sum()/w.sum()])
    return np.array(points)


def triangles(points):
    tri = points[np.array(list(combinations(range(len(points)), 3)))]
    sides = np.linalg.norm(tri[:, [1, 2, 0]] - tri[:, [2, 0, 1]], axis=2)
    tri = np.take_along_axis(tri, sides.argsort(axis=1)[:, :, None], axis=1)
    sides.sort(axis=1)
    keep = (sides[:, 0] > 45) & (np.diff(sides).min(axis=1) > 3)
    return tri[keep], sides[keep, :2] / sides[keep, 2:]


def similarity(a, b):
    x = a - a.mean(axis=-2, keepdims=True)
    y = b - b.mean(axis=-2, keepdims=True)
    u, d, vt = np.linalg.svd(x.swapaxes(-1, -2) @ y)
    scale = d.sum(axis=-1) / (x*x).sum(axis=(-2, -1))
    mat = (u @ vt) * scale[..., None, None]
    return mat, (b - a @ mat).mean(axis=-2)


def register(catalog, plate):
    stars = detections(plate)
    src, ratios = triangles(catalog)
    dst, features = triangles(stars)
    d, idx = cKDTree(features).query(ratios)
    # RANSAC on canonical triangle correspondences, allowing both parities.
    pick = np.random.default_rng(42).permutation(np.flatnonzero(d < .0009))[:700]
    matrices, shifts = similarity(src[pick], dst[idx[pick]])
    tree = cKDTree(stars)
    dist, _ = tree.query(catalog @ matrices + shifts[:, None])
    best = (dist < .8).sum(axis=1).argmax()
    mat, shift = matrices[best], shifts[best]
    for threshold in (1., .45, .28, .2):
        dist, j = tree.query(catalog @ mat + shift)
        keep = dist < threshold
        assert keep.sum() >= 10
        mat, shift = similarity(catalog[keep], stars[j[keep]])
    # Refine centroid moments with a moving footprint rather than a pixel-locked one.
    dist, j = tree.query(catalog @ mat + shift)
    targets = catalog[dist < .35]
    pts = stars[j[dist < .35]]
    y, x = np.mgrid[-5:6, -5:6]
    pixels = np.rint(pts).astype(int)[:, None, None, :] + np.stack([x, y], axis=-1)
    cut = plate[pixels[..., 1], pixels[..., 0]]
    cut -= np.median(cut, axis=(1, 2), keepdims=True)
    for _ in range(5):
        d = np.linalg.norm(pixels-pts[:, None, None, :], axis=3)
        w = cut * np.clip(3.5-d, 0, 1)
        pts = (pixels*w[..., None]).sum(axis=(1, 2))/w.sum(axis=(1, 2))[:, None]
    keep = np.ones(len(pts), bool)
    for threshold in (.24, .17, .15):
        mat, shift = similarity(targets[keep], pts[keep])
        keep = np.linalg.norm(pts-(targets @ mat + shift), axis=1) < threshold
    mirrored = bool(np.linalg.det(mat) < 0)
    angle = np.degrees(np.arctan2(-mat[1, 0], mat[1, 1]))
    info = dict(mirrored=mirrored, rotation_deg=float(angle), scale_factor=float(np.linalg.norm(mat[1])*1.40))
    return info, mat, shift


def center(img):
    # Iterative moments on the last two axes.
    offset = 0.
    sky = np.median(img, axis=(-2, -1), keepdims=True)
    for radius in (9, 7, 6):
        delta = GRID - offset
        dist = np.sqrt(delta[..., 0]**2 + delta[..., 1]**2)
        signal = (img - sky) * np.clip(radius+.5-dist, 0, 1)
        pos = (signal.reshape(*signal.shape[:-2], -1) @ GRID.reshape(-1, 2))
        pos /= signal.sum(axis=(-2, -1))[..., None]
        offset = pos[..., None, None, :]
    return pos


def sample(im, coords):
    return cv2.remap(im, coords.astype('f'), None, cv2.INTER_CUBIC)


def cutouts(catalog, mat, shift, plate):
    # The nominal detector sampling axes are known up to each window's D4.
    step = .654 * rotation(-133.2) @ mat
    centers = catalog @ mat + shift
    px = centers[:, None, None, :] + GRID @ step
    return sample(plate, px.reshape(-1, 32, 2)).reshape(-1, 32, 32)


def coadd(cube):
    # Align each window independently, without using a plate exposure as a key.
    pos = center(cube)
    bg = np.median(cube, axis=(2, 3), keepdims=True)
    stack = []
    for block, offsets in zip(cube-bg, pos):
        stack.append([sample(cv2.GaussianBlur(im, (7, 7), .95), GRID+15.5+p)
                      for im, p in zip(block, offsets)])
    return np.median(stack, axis=0)


def normalize(a):
    flat = a[..., 5:-5, 5:-5].reshape(*a.shape[:-2], -1)
    flat = flat - flat.mean(axis=-1, keepdims=True)
    return flat / np.maximum(np.linalg.norm(flat, axis=-1, keepdims=True), 1.e-8)


def match(tiles, patches, catalog):
    # Exclude the secondaries (not separately tracked), masked sky and detector edges.
    valid = (patches[:, 5:-5, 5:-5] > 0).mean(axis=(1, 2)) > .94
    for i, j in cKDTree(catalog).query_pairs(4.5):
        peaks = patches[[i, j], 14:18, 14:18].max(axis=(1, 2))
        valid[[i, j][peaks.argmin()]] = False
    keys = np.where(valid)[0]
    local = patches[keys]
    pos = center(local)
    local = np.stack([sample(im, GRID+15.5+p) for im, p in zip(local, pos)])
    # Band-limit the smaller pixels to match the coarser plate point sampling.
    views = np.stack([np.rot90(tiles[:, :, ::sign], k, axes=(1, 2))
                      for sign in (1, -1) for k in range(4)])
    scores = normalize(views) @ normalize(local).T
    def power(stamps):
        z = stamps[:, 6:26, 6:26]
        return np.linalg.norm(z - np.median(stamps, axis=(1, 2), keepdims=True), axis=(1, 2))
    ratio = np.log(power(tiles)[:, None] / power(local))
    # Fit the common contrast change from plate interpolation on initial matches.
    row, col = linear_sum_assignment(1 - scores.max(axis=0) + .25*ratio**2)
    ratio -= np.median(ratio[row, col])
    cost = 1 - scores.max(axis=0) + .7*ratio**2
    row, col = linear_sum_assignment(cost)
    return keys[col], cost, keys, scores, ratio


def astrometry(folder, catalog, images, segments, verbose=False):
    plates = {p.name: cv2.imread(str(p), -1).astype(float)/2 for p in sorted(folder.glob('plate_*.png'))}
    sky = np.array([np.median(im[im > 0]) for im in plates.values()])
    groups = []
    for seg in segments:
        m = len(seg)//2
        groups.append(images[seg[m-5:m+6]])
    levels = np.array([np.median(z) for z in groups])
    # A common sky offset is immaterial; use squared differences to break L1 ties.
    _, assignment = linear_sum_assignment((levels[:, None] - sky)**2)
    info, ids = {}, []
    for e, i in enumerate(assignment):
        name = list(plates)[i]
        plate = plates[name]
        params, mat, shift = register(catalog, plate)
        info[name] = dict(segment_index=e+1, **params)
        tiles = coadd(groups[e])
        patches = cutouts(catalog, mat, shift, plate)
        index, cost, keys, scores, ratio = match(tiles, patches, catalog)
        ids.append(index)
        if verbose:
            print(name, params, levels[e], sky[i])
    return info, np.stack(ids)


# Primary, secondary, differential standard (one-based catalog numbers).
PAIRS = [(33, 21, 7), (17, 24, 7), (29, 32, 7), (5, 27, 7)]


def aligned(cube):
    pos = center(cube)
    ref = cube.sum(axis=(0, 2, 3)).argmax()
    # Crops recenter in steps of four binned pixels. Circular coherence
    # isolates common tracking motion even when crops jump asynchronously.
    trials = pos.transpose(1, 0, 2)[:, None] @ D4
    phases = np.exp(.5j*np.pi*(trials - pos[:, ref]))
    strength = abs(phases.mean(axis=2)).mean(axis=2)
    orient = D4[strength.argmax(axis=1)]
    drift = np.einsum('tji,jik->tjk', pos, orient)
    phase = np.exp(.5j*np.pi*(drift - pos[:, ref, None]))
    delta = np.angle(phase.mean(axis=0))*2/np.pi
    predicted = pos[:, ref, None] + delta
    predicted += 4*np.rint((drift - predicted)/4)
    # Predict weak-source shifts from the bright star, not from noisy cores.
    offsets = np.einsum('tji,jki->tjk', predicted, orient)
    grid = GRID @ orient[:, None].transpose(0, 1, 3, 2) + 15.5
    stack = np.zeros_like(cube[0])
    count = np.zeros_like(stack)
    for frame, off in zip(cube, offsets):
        for j, (im, g, p) in enumerate(zip(frame, grid, off)):
            px = (g+p).astype('f')
            valid = ((px >= 0) & (px <= 31)).all(axis=2)
            stack[j] += valid * cv2.remap(im, px, None, cv2.INTER_CUBIC,
                                          borderMode=cv2.BORDER_REFLECT_101)
            count[j] += valid
    return stack / np.maximum(count, 1)


def templates(stack, n):
    r = np.hypot(X, Y)
    sub = stack - np.median(stack[:, (r>12) & (r<15)], axis=1)[:, None, None]
    flux = sub[:, r<10].sum(axis=1)
    bright = np.argsort(-flux)[:n]
    psf = np.median(sub[bright]/flux[bright, None, None], axis=0)
    psf /= psf[r<10].sum()
    return psf, flux


def binary_fit(image, psf, sep, radius):
    # Keep the outer sky constraint when varying the core footprint.
    r = np.hypot(X, Y)
    mask = r < 13.5
    weights = .5 + .5*np.clip(radius+1-r[mask], 0, 1)
    weights[r[mask]>11] = 1.
    xy = GRID[mask]
    data = image[mask]
    coeff = spline_filter(psf)

    def psf_at(c, width):
        pix = (xy - c) / width + 15.5
        return map_coordinates(coeff, pix.T[::-1], prefilter=False) / width**2

    def solve(params, d):
        offset, width = params[:2], params[2]
        design = np.column_stack([psf_at(offset, width), psf_at(offset+d, width), np.ones(len(xy))])
        vals = np.linalg.lstsq(design*weights[:, None], data*weights, rcond=None)[0]
        return (design @ vals - data)*weights, vals

    def fit_pair(d):
        result = least_squares(lambda o: solve(o, d)[0], np.r_[-.22*d, 1.], ftol=1e-7)
        return result.cost, solve(result.x, d)[1][:2]

    # Swapping both fluxes and reversing the vector is the same fit.
    _, fluxes = min((fit_pair(d) for d in sep @ D4), key=lambda z: z[0])
    return max(fluxes), min(fluxes)


def transit_apertures(image, radii):
    axes = (1, 2)
    background = np.median(image, axis=axes, keepdims=True)
    x = y = 0
    for r in (10, 8, 7, 7):
        dist = np.hypot(X - x, Y - y)
        moment = (image - background) * np.clip(r + 0.5 - dist, 0, 1)
        moment /= moment.sum(axis=axes, keepdims=True)
        x = (moment * X).sum(axis=axes, keepdims=True)
        y = (moment * Y).sum(axis=axes, keepdims=True)
    dist = np.hypot(X - x, Y - y)
    ring = np.where((dist >= 11.5) & (dist < 15.5), image, np.nan)
    sky = np.nanmedian(ring, axis=axes, keepdims=True)
    scale = 1.4826 * np.nanmedian(abs(ring - sky), axis=axes, keepdims=True)
    for _ in range(2):
        keep = abs(ring - sky) < 3.5 * scale
        sky = np.nanmean(np.where(keep, ring, np.nan), axis=axes, keepdims=True)
    return np.stack([((image - sky) * np.clip(r + 0.5 - dist, 0, 1)).sum(axis=axes) for r in radii])


def common_flux(images, segments, ids, radii):
    # Omit the known blended S05 from the full-night ensemble.
    common = np.array(sorted(set.intersection(*map(set, ids)) - {4}))
    flux = np.empty((len(radii), len(images), len(common)))
    for seg, labels in zip(segments, ids):
        slots = np.array([list(labels).index(s) for s in common])
        for k in seg:
            flux[:, k] = transit_apertures(images[k, slots], radii)
    return flux, common


def trapezoid(t, mid, duration, ramp):
    return np.clip((duration / 2 - abs(t - mid)) / ramp, 0, 1)


def fit_transit(t, airmass, ratio):
    y = 1000 * np.log(ratio / np.median(ratio))
    base = np.column_stack((np.ones(len(t)), airmass - 1.5))
    scale = max(1, median_abs_deviation(np.diff(y), scale='normal') / np.sqrt(2))
    span = np.ptp(t)
    seeds = []
    for mid in t[0] + span * np.arange(.25, .8, .1):
        for duration in span * np.array([.2, .4, .6, .75]):
            if mid - duration/2 <= t[0] or mid + duration/2 >= t[-1]:
                continue
            for ramp in duration * np.array([.12, .29]):
                design = np.column_stack((base, -trapezoid(t, mid, duration, ramp)))
                coeff = np.linalg.lstsq(design, y, rcond=None)[0]
                loss = np.log1p(((y - design @ coeff) / scale) ** 2).sum()
                seeds.append((loss, [*coeff, mid, duration, ramp / duration]))

    def residual(p):
        mid, duration, frac = p[-3:]
        return y - base @ p[:-4] + p[-4] * trapezoid(t, mid, duration, frac * duration)

    n = base.shape[1] + 1
    bounds = ([-np.inf] * n + [t[0], .1*span, .03], [np.inf] * n + [t[-1], span, .5])
    result = least_squares(residual, min(seeds)[1], bounds=bounds,
                           loss='soft_l1', f_scale=1.6 * scale)
    amp, mid, duration, frac = result.x[-4:]
    err = result.fun
    good = abs(err) < 4 * median_abs_deviation(err, scale='normal')
    template = trapezoid(t, mid, duration, frac * duration)[good]
    design = np.column_stack((base[good], -template))
    variance = np.sum(err[good] ** 2) / (len(template) - n)
    snr = amp / np.sqrt(variance * np.linalg.inv(design.T @ design)[-1, -1])
    return snr, dict(t_ingress_sec=mid - duration / 2, t_mid_sec=mid,
                     t_egress_sec=mid + duration / 2,
                     transit_depth_ppm=-1e6 * np.expm1(-amp / 1000))


def transit(t, air, flux, common, cap=1):
    median = np.median(flux, axis=0)
    weights = np.minimum(median, cap * np.sort(median)[-3])
    fits = []
    for j in range(len(median)):
        w = weights.copy()
        w[j] = 0
        ratio = flux[:, j] / ((flux / median) @ w)
        fits.append(fit_transit(t, air, ratio))
    j = int(np.argmax([score for score, _ in fits]))
    _, values = fits[j]
    return dict(transit_star_id=f'S{common[j]+1:02d}', **values)


def deblend(stacks, ids, lengths, catalog, radius=10, n=9):
    totals = np.zeros((len(PAIRS), 3))
    for stack, labels, count in zip(stacks, ids, lengths):
        psf, flux = templates(stack, n)
        slots = {k+1: j for j, k in enumerate(labels)}
        for i, (primary, secondary, standard) in enumerate(PAIRS):
            if primary not in slots:
                continue
            delta = catalog[secondary-1] - catalog[primary-1]
            sep = delta @ rotation(133.2) / .654
            f1, f2 = binary_fit(stack[slots[primary]], psf, sep, radius)
            totals[i] += count * np.array([f1, f2, flux[slots[standard]]])
    mags = -2.5 * np.log10(totals[:, 0] / totals[:, 2])
    return {f'S{p:02d}_minus_S{r:02d}': m for (p, _, r), m in zip(PAIRS, mags)}, totals[:, 1] / totals[:, 0]


def inputs(folder):
    rows = json.loads((folder / 'series.json').read_text())
    table = json.loads((folder / 'catalog_sky.json').read_text())
    catalog = np.array([table[k] for k in sorted(table)])
    t = np.array([row['t_sec'] for row in rows])
    air = np.array([row['airmass'] for row in rows])
    return rows, catalog, t, air


def infer(folder):
    rows, catalog, t, air = inputs(folder)
    images, segments = load(folder, rows)
    plates, ids = astrometry(folder, catalog, images, segments)
    stacks = [aligned(images[s]) for s in segments]
    mags, _ = deblend(stacks, ids, list(map(len, segments)), catalog)
    flux, common = common_flux(images, segments, ids, [9])
    return dict(deblended_mag_diff=mags, transit=transit(t, air, flux[0], common))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--assets', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    args.output.write_text(json.dumps(infer(args.assets), allow_nan=False, indent=2) + '\n')
PYTHON
