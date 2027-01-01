"""Render measured fragments, preserving scale and sharing one Cartesian frame per object.
Usage: python build.py source_directory empty_destination
Requires numpy and Pillow. No geometry library or source MATLAB code.
"""

import json
import sys
import zipfile
import re
import csv
import random
from pathlib import Path as P
from collections import defaultdict
import numpy as np
from PIL import Image


def items(root):
    return sorted(
        [
            r["file_name"]
            for r in csv.DictReader(next(root.glob("*.csv")).open())
            if r["class"] == "Blank"
        ]
    )


def load(z, f):
    b = z.read("3D_meshes/" + f)
    m = re.search(rb"end_header\r?\n", b)
    head = b[: m.end()]
    sz = int(re.search(b"element vertex (\\d+)", head)[1])
    x = (
        np.frombuffer(b, dtype="<f4", count=sz * 3, offset=m.end())
        .reshape(-1, 3)
        .astype(float)
    )
    faces = np.frombuffer(
        b, dtype=[("n", "u1"), ("ptr", "<i4", 3)], offset=m.end() + 12 * sz
    )
    assert (faces["n"] == 3).all()
    return x, faces["ptr"]


def project(xyz, faces, res=172):
    """Exact orthographic ray against each triangle at pixel centers."""
    p = xyz[faces].astype("f")
    hi = np.minimum(np.floor(p[:, :, :2].max(1)).astype(int), res - 1)
    lo = np.maximum(np.ceil(p[:, :, :2].min(1)).astype(int), 0)
    width, height = np.maximum(0, hi - lo + 1).T
    count = width * height
    m = np.repeat(np.arange(len(count)), count)
    m0 = np.repeat(np.cumsum(count) - count, count)
    u = np.arange(len(m)) - m0
    i = lo[m, 0] + u % width[m]
    j = lo[m, 1] + u // width[m]
    a, v, w = p[:, 0], p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]
    dx = i - a[m, 0]
    dy = j - a[m, 1]
    det = (v[:, 0] * w[:, 1] - v[:, 1] * w[:, 0])[m]
    with np.errstate(divide="ignore", invalid="ignore"):
        s = (dx * w[m, 1] - dy * w[m, 0]) / det
        t = (dy * v[m, 0] - dx * v[m, 1]) / det
        good = (s >= 0) & (t >= 0) & (s + t <= 1)
    z = a[m[good], 2] + s[good] * v[m[good], 2] + t[good] * w[m[good], 2]
    far = np.full((res, res), np.inf)
    near = -far
    np.minimum.at(far, (j[good], i[good]), z)
    np.maximum.at(near, (j[good], i[good]), z)
    return near, far


def photo(im, sign):
    """Two oblique exposures, each 45 degrees off normal."""
    lights = np.array([[1.0, 0, 1.0], [0, 1.0, 1.0]]) / np.sqrt(2)

    def delta(axis):
        with np.errstate(invalid="ignore"):
            return np.roll(im, -1, axis=axis) - im

    dx, dy = delta(1), delta(0)
    inside = np.isfinite(dx) & np.isfinite(dy)
    pixels = np.zeros((*im.shape, 2), np.uint8)
    s = 1 if sign == "hi" else -1
    normal = np.column_stack((-s * dx[inside], -s * dy[inside], np.ones(inside.sum())))
    L = (normal / np.linalg.norm(normal, axis=1, keepdims=True)) @ lights.T
    pixels[inside] = np.rint(255 * np.clip(L, 0, 1)).astype(np.uint8)
    return np.hstack([pixels[:, :, 0], pixels[:, :, 1]])


def build(root, out):
    z = zipfile.ZipFile(root / "3D_meshes.zip")
    assets = out / "assets"
    assets.mkdir(parents=True, exist_ok=False)
    fs = items(root)
    assert len(fs) == 131
    random.Random(572213).shuffle(fs)
    step = []
    strikes = defaultdict(list)
    axes = {}
    for num, name in enumerate(fs, 1):
        x, f = load(z, name)
        # Fix otherwise arbitrary signs of the three principal axes across BLAS versions.
        supplied = P(__file__).with_name("frames.json")
        if supplied.is_file():
            frame = json.loads(supplied.read_text())[name]
        else:
            u = x - x.mean(0)
            Q = np.linalg.eigh(u.T @ u)[1][:, ::-1].copy()
            if np.linalg.det(Q) < 0:
                Q[:, 1] *= -1
            frame = Q.tolist()
        axes[name] = frame
        x = (x - x.mean(0)) @ np.asarray(frame)
        x = x - (x.max(0) + x.min(0)) / 2
        pitch = np.ptp(x, axis=0).max() / 166
        step.append([num, round(float(pitch), 10)])
        for k, key in enumerate("xyz"):
            a = (k + 1) % 3
            b = (k + 2) % 3
            data = x[:, [a, b, k]] / pitch
            data[:, :2] += 85.5
            for sign, im in zip(("hi", "lo"), project(data, f)):
                # Same two exposures on every fragment, with no texture.
                pixels = photo(im, sign)
                Image.fromarray(pixels).save(assets / f"F{num:03}_{key}_{sign}.png")
        strikes[P(name).stem.split("_")[0]].append(num)
        print(num, name, step[-1][1], flush=True)
    with (assets / "pitch.csv").open("w") as f:
        w = csv.writer(f)
        w.writerow(["fragment", "mm_per_pixel"])
        w.writerows(step)
    assert max(map(len, strikes.values())) == 2
    with next(root.glob("*.csv")).open() as f:
        preservations = {r["file_name"]: r["preservation"] for r in csv.DictReader(f)}
    pairs = sorted(
        sorted(v, key=lambda n: preservations[fs[n - 1]] != "Proximal")
        for v in strikes.values()
        if len(v) == 2
    )
    assert len(pairs) == 2
    (out / "source_order.json").write_text(json.dumps(fs, indent=1) + "\n")
    (out / "frames.json").write_text(json.dumps(axes, indent=1) + "\n")
    (out / "gt.json").write_text(json.dumps({"pairs": pairs}) + "\n")


if __name__ == "__main__":
    build(P(sys.argv[1]), P(sys.argv[2]))
