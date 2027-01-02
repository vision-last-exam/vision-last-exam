"""Mask-aware similarity registration of engraved relief."""

import os
import json
from pathlib import Path
import numpy as np
import cv2 as cv


cv.setNumThreads(1)


def features(im, n):
    """Locally normalized relief, edge contrast, double-angle orientation and support."""
    u = cv.resize(im, (n, n), interpolation=cv.INTER_AREA).astype(np.float32)
    y, x = np.mgrid[:n, :n] - (n - 1) / 2
    m = (np.hypot(x, y) < 0.445 * n).astype(np.float32)

    def smooth(x, s):
        return cv.GaussianBlur(x, (0, 0), s)

    v = smooth(u, n / 75)
    h = v - smooth(u, n / 21)
    h /= np.sqrt(smooth(h * h, n / 14) + 35)
    dx = cv.Sobel(v, cv.CV_32F, 1, 0)
    dy = cv.Sobel(v, cv.CV_32F, 0, 1)
    energy = dx**2 + dy**2
    norm = energy + 0.5 * smooth(energy, n / 12) + 80
    amp = np.sqrt(energy)
    e = (amp - smooth(amp, n / 18)) / np.sqrt(smooth(energy, n / 12) + 80)
    return np.dstack(
        (h * m, e * m, (dx**2 - dy**2) / norm * m, 2 * dx * dy / norm * m, m)
    )


def warp(a, angle, scale, x=0, y=0):
    """Also rotate the two orientation channels as a spin-2 field."""
    n = len(a)
    M = cv.getRotationMatrix2D(((n - 1) / 2,) * 2, float(angle), float(scale))
    M[:, 2] += (x, y)
    b = cv.warpAffine(a, M, (n, n))
    t = np.deg2rad(angle * 2)
    cs, sn = np.cos(t), np.sin(t)
    b[:, :, 2], b[:, :, 3] = (
        b[:, :, 2] * cs + b[:, :, 3] * sn,
        b[:, :, 3] * cs - b[:, :, 2] * sn,
    )
    return b


def search(q, c):
    top = []
    pad = cv.copyMakeBorder(q[:, :, :4], 15, 15, 15, 15, 0)
    for angle in range(0, 360, 6):
        for sc in [0.79, 0.87, 0.96, 1.06, 1.17, 1.29]:
            b = warp(c, angle, sc)
            w = np.array([0.76, 1, 1, 1], np.float32)
            t = cv.matchTemplate(pad, b[:, :, :4] * w, cv.TM_CCORR)
            _, score, _, (x, y) = cv.minMaxLoc(t)
            top.append((score / sc, angle, sc, x - 15, y - 15))
    return max(top)


def peaks(q, c, seed):
    n = len(q)
    p = n // 3
    ang, sc, x, y = seed
    results = []
    pad = cv.copyMakeBorder(q[:, :, :4], p, p, p, p, 0)
    for angle in np.arange(ang - 6, ang + 7, 2):
        for scale in sc * np.arange(0.88, 1.121, 0.04):
            b = warp(c, angle, scale)
            t = cv.matchTemplate(pad, b[:, :, :4], cv.TM_CCORR)
            _, score, _, (u, v) = cv.minMaxLoc(t)
            results.append((score / scale, angle, scale, u - p, v - p))
    return max(results)


def stats(q, c, r):
    """Cosine similarities on the valid, overlapping interior only."""
    b = warp(c, *r[1:])
    mask = q[:, :, 4] * b[:, :, 4]

    def calc(a, b):
        return np.sum(a * b * mask) / np.sqrt(
            np.sum(a * a * mask) * np.sum(b * b * mask)
        )

    return [float(calc(q[:, :, k], b[:, :, k])) for k in range(4)]


def refine(q, c, seed):
    """Fit one similarity to local patch offsets, with a subpixel peak per patch."""
    b = warp(c, *seed[1:])
    mask = (q[:, :, 4] * b[:, :, 4] > 0.98).astype(np.float32)
    src, dst = [], []
    for y in range(10, len(q) - 10, 8):
        for x in range(10, len(q) - 10, 8):
            if mask[y - 8 : y + 9, x - 8 : x + 9].min() == 0:
                continue
            tpl = q[y - 5 : y + 6, x - 5 : x + 6, :4]
            search_area = b[y - 8 : y + 9, x - 8 : x + 9, :4]
            sim = cv.matchTemplate(search_area, tpl, cv.TM_CCORR_NORMED)
            _, val, _, (i, j) = cv.minMaxLoc(sim)
            if val < 0.3 or not (0 < i < 6 and 0 < j < 6):
                continue

            def delta(a, b, c):
                return 0.5 * (c - a) / max(2 * b - a - c, 1e-6)

            dx = delta(sim[j, i - 1], val, sim[j, i + 1])
            dy = delta(sim[j - 1, i], val, sim[j + 1, i])
            src.append([x + i - 3 + dx, y + j - 3 + dy])
            dst.append([x, y])
    if len(src) < 6:
        return seed
    M, keep = cv.estimateAffinePartial2D(
        np.float32(src), np.float32(dst), method=cv.RANSAC, ransacReprojThreshold=1.5
    )
    if M is None or keep.sum() < 6:
        return seed
    _, angle, scale, tx, ty = seed
    center = (len(q) - 1) / 2
    offset = M @ np.array([center + tx, center + ty, 1]) - center
    rot = np.rad2deg(np.arctan2(M[0, 1], M[0, 0]))
    factor = np.hypot(M[0, 0], M[0, 1])
    proposal = (0, angle + rot, scale * factor, *offset)
    # Keep a refinement only when it also improves agreement over the whole overlap.
    return max([seed, proposal], key=lambda t: sum(stats(q, c, t)))


def direction(im, n, sig):
    """Smooth the unsigned angle field before comparing contours."""
    u = cv.resize(im, (n, n), interpolation=cv.INTER_AREA).astype("f")
    y, x = np.mgrid[:n, :n] - (n - 1) / 2
    m = (np.hypot(x, y) < 0.465 * n).astype("f")

    def blur(a, s):
        return cv.GaussianBlur(a, (0, 0), s)

    v = blur(u, sig)
    dx = cv.Sobel(v, 5, 1, 0)
    dy = cv.Sobel(v, 5, 0, 1)
    en = dx**2 + dy**2
    norm = en + 0.35 * blur(en, 6) + 10
    a = blur(
        np.dstack([(dx**2 - dy**2) / norm, 2 * dx * dy / norm, en / norm])
        * m[:, :, None],
        sig,
    )
    return np.dstack((a, m))


def rotate_field(a, angle, scale, x, y):
    n = len(a)
    M = cv.getRotationMatrix2D(((n - 1) / 2,) * 2, float(angle), float(scale))
    M[:, 2] += (x, y)
    b = cv.warpAffine(a, M, (n, n))
    t = np.deg2rad(angle * 2)
    cs, sn = np.cos(t), np.sin(t)
    b[:, :, 0], b[:, :, 1] = (
        b[:, :, 0] * cs + b[:, :, 1] * sn,
        b[:, :, 1] * cs - b[:, :, 0] * sn,
    )
    return b


def sim(q, c, p):
    b = rotate_field(c, *p)
    m = q[:, :, 3] * b[:, :, 3]
    a = q[:, :, :2]
    d = b[:, :, :2]

    def dot(u, v):
        return u[:, :, 0] * v[:, :, 0] + u[:, :, 1] * v[:, :, 1]

    return float(
        (dot(a, d) * m).sum() / np.sqrt((dot(a, a) * m).sum() * (dot(d, d) * m).sum())
    )


def optimize(q, c, p):
    """Bounded coordinate search, halving the step four times."""
    best = sim(q, c, p)
    for h in [2, 1, 0.5, 0.25]:
        for _ in range(4):
            old = best
            for dp in np.diag([2 * h, h * 0.025, h, h]):
                best, p = max(
                    [(best, p)] + [(sim(q, c, r), r) for r in (p + dp, p - dp)],
                    key=lambda x: x[0],
                )
            if old == best:
                break
    return best, p


def read(path):
    return cv.imread(str(path), 0)


def solve(folder, side):
    q = read(folder / f"q_{side}.png")
    ref = features(q, 64)
    high = features(q, 96)

    def compare(p):
        im = read(p)
        res = search(ref, features(im, 64))
        fine = features(im, 96)
        result = refine(high, fine, peaks(high, fine, res[1:]))

        pose = np.array(result[1:], dtype=float)
        for n in (96, 192):
            if n == 192:
                pose[2:] *= 2
            score, pose = optimize(direction(q, n, 1.4), direction(im, n, 1.4), pose)
            if n == 96:
                coarse = score
        # Reject broad shading and shared silhouette in the final detail pass.
        fields = [direction(image, 192, 1.5) for image in (q, im)]
        for field in fields:
            field[:, :, :2] -= cv.GaussianBlur(field[:, :, :2], (0, 0), 3)
        detail, pose = optimize(*fields, pose)
        # Floor prevents unstable ratios when the gross designs barely register.
        score = detail / max(0.4, coarse)
        pose[2:] /= 2
        return dict(
            id=p.stem.split("_")[0],
            score=score,
            pose=pose.tolist(),
            coarse=coarse,
            detail=detail,
        )

    scores = sorted(
        map(compare, sorted(folder.glob(f"c*_{side}.png"))), key=lambda r: -r["score"]
    )
    print(json.dumps({side: scores}), flush=True)
    return scores[0]["id"]


if __name__ == "__main__":
    ws = Path(os.getenv("VLE_WORKSPACE_DIR", "/workspace"))
    ans = {
        name + "_match": solve(ws / "assets", side)
        for name, side in [("obverse", "obv"), ("reverse", "rev")]
    }
    (ws / "answer.json").write_text(json.dumps(ans) + "\n")
