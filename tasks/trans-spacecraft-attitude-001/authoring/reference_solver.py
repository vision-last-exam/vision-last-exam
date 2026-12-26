#!/usr/bin/env python3
"""Offline contour registration. Inputs are calibration.json and the native event strips."""

import argparse
import json
from pathlib import Path

import cv2
import numpy as np
from scipy.fft import irfft2, rfft2
from scipy.optimize import minimize
from scipy.spatial import cKDTree

cv2.setNumThreads(1)
GRID = 4
N = 160
STEPS = 120


# Every roll about the same camera z axis shares this third row.
def make_basis(n):
    z = np.asarray(n) / np.linalg.norm(n)
    y = np.cross(z, [1, 0, 0])
    y /= np.linalg.norm(y)
    return np.array([np.cross(y, z), y, z])


def spin(a):
    c, s = np.cos(a), np.sin(a)
    return np.array([[c, -s], [s, c]])


class Model:
    def __init__(self, cfg, h):
        self.C = np.asarray(cfg["camera"])[:2, 2]
        m = cfg["models"][h["model"]]
        self.f = cfg["camera"][0][0]
        self.d = h["depth"]
        basis = make_basis(h["normal"])
        self.v = np.array(m["points"]) @ basis.T
        self.marks = np.array(m["landmarks"]) @ basis.T

        self.xy, self.gain = self.outline()

    def project(self, p, v):
        return (self.f * v[:, :2] @ spin(p[2]).T + (p[:2] - self.C) * self.d) / (
            v[:, 2:] + self.d
        ) + self.C

    def outline(self):
        # Close gaps of a few pixels in the projected unit-spaced surface samples.
        # Lift the contour back to its nearest sampled depth. Lateral motion then
        # displaces different points by different amounts in the image plane.
        v = self.v
        d = self.d
        q = self.f * v[:, :2] / (v[:, 2:] + d)
        pixels = np.rint((q + 400) * 2).astype("int32")
        mask = np.zeros((1600, 1600), np.uint8)
        mask[pixels[:, 1], pixels[:, 0]] = 255
        mask = cv2.morphologyEx(
            mask,
            cv2.MORPH_CLOSE,
            cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13)),
        )
        arr = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0]
        xy = (
            np.concatenate([a[::3, 0] for a in arr if len(a) > 30]).astype(float) / 2
            - 400
        )
        gain = d / (d + v[cKDTree(q).query(xy)[1], 2:])
        return xy, gain

    def points(self, p):
        return self.xy @ spin(p[2]).T + self.gain * (p[:2] - self.C) + self.C

    def bank(self):
        # Bilinear deposition on the padded correlation lattice. Use the central
        # viewing ray for initialization only. Refine on native sensor samples.
        T = np.zeros((STEPS, N, N), np.float32)
        for i in range(STEPS):
            p = np.array([N * GRID / 2, N * GRID / 2, i * 2 * np.pi / STEPS])
            q = (self.points(p) - p[:2]) / GRID
            q0 = np.floor(q).astype(int)
            x, y = q0.T
            u, v = (q - q0).T
            for j, k, w in [
                (0, 0, (1 - u) * (1 - v)),
                (1, 0, u * (1 - v)),
                (0, 1, (1 - u) * v),
                (1, 1, u * v),
            ]:
                np.add.at(T[i], ((y + k) % N, (x + j) % N), w / len(y))
        return rfft2(T).conj()


def blur(x, sigma):
    return cv2.GaussianBlur(x, (0, 0), sigma)


def energy(a):
    # Event polarity changes with edge direction. Pool signed and unsigned
    # responses separately before discounting high local noise under glare.
    v = a.astype("float32") - 128
    u = np.abs(blur(v, 1.0))
    w = blur(np.abs(v), 1.2)
    b = blur(w, 13)
    z = np.maximum(0, u - 0.45 * b) + 0.3 * np.maximum(0, w - 0.8 * b)
    return np.sqrt(z) - 0.50 * blur(np.sqrt(z), 14)


def grid(e, bank, lo, hi):
    # Correlate over translations for each (mount, roll). Discount nearly
    # invisible fits but allow large amounts of missing contour outside the strip.
    a = np.zeros((N, N), "float32")
    sub = blur(e, 2.7)[::GRID, ::GRID]
    a[: len(sub), : sub.shape[1]] = sub
    vol = irfft2(bank * rfft2(a))
    band = np.zeros(N, "float32")
    band[lo // GRID : hi // GRID] = 1
    frac = np.fft.ifft(bank[:, :, 0] * np.fft.fft(band)[None, :], axis=1).real
    vol /= np.maximum(0.20, frac[:, :, None]) ** 0.6
    vol = vol[:, : e.shape[0] // GRID, : e.shape[1] // GRID]
    out = []
    for i, w in enumerate(vol):
        y, x = np.unravel_index(w.argmax(), w.shape)
        out.append(
            (
                float(w[y, x]),
                i,
                np.array([GRID * x, GRID * y, 2 * np.pi * (i % STEPS) / STEPS]),
            )
        )
    return sorted(out, reverse=True, key=lambda k: k[0])


def independent(a, b):
    # Suppress nearby starts converging to the same alignment basin.
    return np.linalg.norm(a[:2] - b[:2]) > 16 or np.cos(a[2] - b[2]) < np.cos(
        np.deg2rad(9)
    )


def refine(m, p, images, lo, hi):
    # Differentiate the bilinear image sampler w.r.t. the two offsets and roll.
    # Scale angular steps to pixel-sized movements at a typical silhouette radius.
    h, w = images[0].shape
    scale = np.array([1.0, 1.0, 1 / 130])

    def fun(t):
        z = t * scale
        xy = m.xy @ spin(z[2]).T
        pts = xy + m.gain * (z[:2] - m.C) + m.C
        x, y = np.clip(pts, 0, [w - 2, h - 2]).T
        valid = (
            (pts[:, 0] >= 0)
            & (pts[:, 0] < w - 1)
            & (pts[:, 1] >= 0)
            & (pts[:, 1] < h - 1)
        )
        a, b = x.astype(int), y.astype(int)
        u, v = x - a, y - b
        tl = im[b, a]
        dx = im[b, a + 1] - tl
        dy = im[b + 1, a] - tl
        mix = im[b + 1, a + 1] - tl - dx - dy
        val = tl + dx * u + dy * v + mix * u * v
        gx = dx + mix * v
        gy = dy + mix * u
        gx *= valid
        gy *= valid
        val *= valid
        g = m.gain[:, 0]
        grad = [
            (gx * g).mean(),
            (gy * g).mean(),
            (xy[:, 0] * gy - xy[:, 1] * gx).mean(),
        ]
        return -val.mean(), -scale * grad

    t = p / scale
    for im in images:
        a = minimize(
            fun, t, jac=True, method="BFGS", options={"maxiter": 24, "gtol": 1e-4}
        )
        t = a.x
    q = t * scale
    y = m.points(q)[:, 1]
    frac = np.mean((y >= lo) & (y < hi))
    return -a.fun / max(0.2, frac) ** 0.6, q


def solve(a, models, bank, lo, depth=12, feature=energy):
    hi = lo + len(a)
    e = np.zeros((560, 592), "float32")
    e[lo:hi] = feature(a)
    seeds = grid(e, bank, lo, hi)
    bm = [[] for _ in models]
    for s, i, p in seeds:
        k = i // STEPS
        if len(bm[k]) < depth and all(independent(p, t) for t in bm[k]):
            bm[k].append(p)
    ims = [blur(e, s) for s in [4.5, 2.0, 1.1]]
    results = []
    for k, poses in enumerate(bm):
        for p in poses:
            val, q = refine(models[k], p, ims, lo, hi)
            # Partial length compensation favors support along extended edges.
            results.append((val * (len(models[k].xy) / 500) ** 0.32, k, q))
    return sorted(results, reverse=True, key=lambda x: x[0]), seeds


def load(workspace):
    cfg = json.loads((workspace / "calibration.json").read_text())
    models = [Model(cfg, h) for h in cfg["fixtures"]]
    return cfg["top"], models, np.concatenate([m.bank() for m in models])


def read(workspace, index):
    return cv2.imread(str(workspace / f"{index:03d}.png"), cv2.IMREAD_GRAYSCALE)


def prediction(models, k, p):
    model = models[k]
    xy = np.rint(model.project(p, model.marks)).astype(int)
    return {"profile": int(k), "xy": np.clip(xy, 0, [591, 559]).tolist()}


def run(workspace, details=None):
    offsets, models, bank = load(workspace)
    answers = []
    for index, top in enumerate(offsets):
        ranked, _ = solve(read(workspace, index), models, bank, top)
        best, k, p = ranked[0]
        answers.append(prediction(models, k, p))
        if details is not None:
            runners = [r for r in ranked if r[1] != k or independent(p, r[2])]
            second, j, q = runners[0]
            details.append(
                {
                    "index": index,
                    "profile": k,
                    "fit": p.tolist(),
                    "score": float(best),
                    "runner_profile": j,
                    "runner_fit": q.tolist(),
                    "runner_score": float(second),
                    "relative_gap": float((best - second) / best),
                    "other_profile_score": float(
                        max(v for v, t, _ in ranked if t != k)
                    ),
                    "refined": len(ranked),
                }
            )
    return {"frames": answers}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", type=Path, default=Path("/workspace"))
    parser.add_argument("--diagnostics", type=Path)
    args = parser.parse_args()
    details = []
    result = run(args.workspace, details)
    (args.workspace / "answer.json").write_text(json.dumps(result) + "\n")
    if args.diagnostics:
        args.diagnostics.write_text(json.dumps(details, indent=2) + "\n")
