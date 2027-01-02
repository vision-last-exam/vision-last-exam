"""Recover the pairing from only the released scans.

Run with Python 3.11, OpenCV and NumPy in a scratch directory.
Usage: python residual.py /path/to/environment/assets
"""
import concurrent.futures as cf
from itertools import product
import json
from pathlib import Path as P
import sys

import cv2 as c
import numpy as np

c.setNumThreads(1)


def blur(a, s):
    return c.GaussianBlur(a, (0, 0), s)


def ridge(a, s, octa):
    """Remove diffuse dye background. Encode unsigned ridge orientation at twice the angle."""
    a = a.astype('float32')
    b = blur(a, s)
    v = b - blur(b, 3.6 * s)
    sd = np.sqrt(blur(v ** 2, 6 * s) + np.mean(v ** 2) * 0.38)
    a = v / (sd + 1e-05)
    xx = c.Sobel(a, -1, 2, 0)
    yy = c.Sobel(a, -1, 0, 2)
    xy = c.Sobel(a, -1, 1, 1)
    mag = np.sqrt((xx - yy) ** 2 + 4 * xy ** 2) + 1e-06
    r = (mag - xx - yy) * 0.5
    w = np.clip(a, 0, 1.6) ** 0.65 * np.clip(r * s * s, 0, 4) ** 0.65
    w *= np.clip(mag / (abs(r) + 0.0001), 0, 1.0)
    if not octa:
        w[blur((b < 7).astype('float32'), s * 2) > 0.01] = 0
    return np.stack((w, w * (yy - xx) / mag, w * 2 * xy / mag), axis=-1)


def feat(a, octa, step):
    q = (1.2, 2.2, 3.7) if octa else (1.6, 3.0, 5.5)
    y = sum((ridge(a, s, octa) * s ** 0.75 for s in q))
    return c.resize(y, (round(a.shape[1] / step), round(a.shape[0] / step)), interpolation=c.INTER_AREA)


def rot(x, sz, deg):
    """Rotate the spatial grid and the two orientation channels together."""
    m = c.getRotationMatrix2D((len(x) * 0.5 - 0.5,) * 2, deg, sz / len(x))
    m[:, 2] += (sz - len(x)) * 0.5
    r = c.warpAffine(x, m, (sz, sz))
    w = np.deg2rad(2 * deg)
    t = r[:, :, 1:].copy()
    r[:, :, 1] = np.cos(w) * t[:, :, 0] - np.sin(w) * t[:, :, 1]
    r[:, :, 2] = np.sin(w) * t[:, :, 0] + np.cos(w) * t[:, :, 1]
    return r


def fit(f, o, scales, angles, step, show=False):
    """Search the macular band, allowing scale, rotation and center to vary."""
    rows = []
    for s in scales:
        sp = round(320 * s / step)
        for deg in angles:
            q = rot(o, sp, deg)
            v = c.matchTemplate(f, q, c.TM_CCORR_NORMED)
            v[:max(0, round(len(f) * 0.22 - sp / 2))] = 0
            v[round(len(f) * 0.78 - sp / 2):] = 0
            _, val, _, (x, y) = c.minMaxLoc(v)
            rows.append([round(val, 5), round((x + sp / 2) * step - 0.5, 2), round((y + sp / 2) * step - 0.5, 2), round(sp * step / 320, 4), float(deg)])
    return max(rows)


def process(f, os, step=5, angles=(-10, -5, 0, 5, 10), scales=np.arange(0.78, 1.81, 0.08), threads=4):
    a = feat(f, False, step)

    def each(item):
        k, o = item
        return (k, fit(a, feat(o, True, step), scales, angles, step))
    with cf.ThreadPoolExecutor(threads) as ex:
        r = list(ex.map(each, os.items()))
    return dict(sorted(r, key=lambda x: -x[1][0]))


def refine(a, b, row):
    """Revisit each candidate at higher resolution without constraining the two poses to agree."""
    _, x, y, scale, angle = row
    k = round(205 * scale)
    xl = max(0, round(x - k))
    yl = max(0, round(y - k))
    tile = a[yl:yl + 2 * k, xl:xl + 2 * k]
    sd = 2
    f = feat(tile, False, sd)
    o = feat(b, True, sd)
    fits = []
    for sc in np.arange(scale - 0.06, scale + 0.061, 0.0125):
        for ang in np.arange(angle - 4, angle + 4.1, 1):
            sp = round(320 * sc / sd)
            q = rot(o, sp, ang)
            if min(f.shape[:2]) < sp:
                continue
            _, v, _, (u, t) = c.minMaxLoc(c.matchTemplate(f, q, c.TM_CCORR_NORMED))
            fits.append([round(v, 5), xl + (u + sp / 2) * sd - 0.5, yl + (t + sp / 2) * sd - 0.5, sp * sd / 320.0, float(ang)])
    return max(fits)


def maps(f, o, pose):
    _, x, y, s, d = pose
    M = c.getRotationMatrix2D((159.5, 159.5), d, s)
    M[:, 2] += [x - 159.5, y - 159.5]
    fa = c.warpAffine(f, M, (320, 320), flags=c.WARP_INVERSE_MAP | c.INTER_LINEAR)
    u = feat(fa, False, 1)
    v = feat(o, True, 1)
    return (fa, u, v)


def ridgeview(a, flow):
    q = sum((ridge(a, t, flow)[:, :, 0] * t for t in (1.4, 2.4, 3.6)))
    return np.uint8(np.clip(c.GaussianBlur(q, (0, 0), 1) * 14, 0, 255))


def localerror(a, b, g=56, r=14):
    """Estimate residual vessel displacement in an array of local neighborhoods."""
    x = range(g // 2 + r, len(b) - g // 2 - r + 1, 32)
    pts = []
    for j in x:
        for i in x:
            t = g // 2
            src = a[j - t - r:j + t + r, i - t - r:i + t + r]
            tpl = b[j - t:j + t, i - t:i + t]
            if np.std(tpl) < 6:
                continue
            v = c.matchTemplate(src, tpl, c.TM_CCOEFF_NORMED)
            _, val, _, (u, w) = c.minMaxLoc(v)
            if val > 0.31:
                pts.append([i, j, u - r, w - r, round(val, 5)])
    p = np.array(pts, dtype=float)
    if len(p) < 4:
        return [None, 0, pts]
    M, inl = c.estimateAffinePartial2D(p[:, :2].copy(), p[:, :2] + p[:, 2:4], ransacReprojThreshold=3.0)
    if M is None:
        return [None, 0, pts]
    e = np.linalg.norm(p[:, :2] @ M[:, :2].T + M[:, 2] - p[:, :2] - p[:, 2:4], axis=1)
    return [round(float(np.median(e)), 3), int(np.sum(e < 3)), pts]


def residual_sweep(fa, flow, pose):
    """Compare the same 108 smoothing, window and search choices for both fields."""
    registered, _, _ = maps(fa, flow, pose)
    dye = ridgeview(registered, False)
    octa = ridgeview(flow, True)
    results = []
    for sigma in (1.25, 1.75, 2.25):
        u = c.GaussianBlur(dye, (0, 0), sigma)
        v = c.GaussianBlur(octa, (0, 0), sigma)
        for width, reach in product(range(44, 89, 4), (10, 14, 18)):
            results.append(localerror(u, v, width, reach)[0])
    return results


if __name__ == '__main__':
    assets = P(sys.argv[1])
    dye = c.imread(str(assets / 'dye_A.png'), 0)
    fields = {p.stem[-2:]: c.imread(str(p), 0) for p in sorted(assets.glob('field_*.png'))}
    assert len(fields) == 55
    ranks = process(dye, fields, step=5, angles=(-9, -4.5, 0, 4.5, 9), scales=np.arange(0.78, 1.11, 0.05))
    top = list(ranks)[:2]
    print('Highest coarse responses', list(ranks.items())[:4])
    errors = {}
    for name in top:
        pose = refine(dye, fields[name], ranks[name])
        errors[name] = residual_sweep(dye, fields[name], pose)
        print(name, pose, np.median(errors[name]))
    votes = np.argmin(list(errors.values()), axis=0)
    print('Votes', {n: int(np.sum(votes == i)) for i, n in enumerate(top)})
    P('local_fit.json').write_text(json.dumps(dict(coarse=ranks, residuals=errors)))
