#!/usr/bin/env python3
"""Check stone outlines by multi-view depth matching.

Poses in cameras.json use lidar odometry and bundle adjustment tied to the lidar map.
Distances are in metres. Image coordinates are in pixels.
"""
import argparse
import json
import math
import os
import re
import urllib.request
from concurrent.futures import ThreadPoolExecutor

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
MISSION = "2024-11-11-12-42-47"
REVISION = "af6b6dd6f91696f8ec8c98134e195514834911b2"
ARCHIVE = f"https://huggingface.co/datasets/leggedrobotics/grand_tour_dataset/resolve/{REVISION}/{MISSION}/images/hdr_front.tar"
WIDTH, HEIGHT, FOCAL = 1200, 800, 1300.0
DEPTHS = np.exp(np.arange(math.log(0.8), math.log(7.0), 0.008)).astype(np.float32)  # metres
SLOPES = [(a, b) for a in (-1.4, 0, 1.4) for b in (-1.4, 0, 1.4)]
HALF, CELLS = 7, 3  # patch radius, grid radius
SPACING, PITCH = 5, 7  # P and B grid spacing
ALIKE, JUMP = 0.75, 0.02  # correlation and relative depth thresholds
SLACK = 0.03  # metres
LANDED, TOUCHING, WHOLE = 0.6, 5, 0.8
FEWEST = 20  # minimum samples per pass


def fetch(folder, frames):
    """Fetch JPEGs by byte range."""
    os.makedirs(folder, exist_ok=True)
    for name, frame in frames.items():
        path = os.path.join(folder, name + ".jpg")
        if not os.path.exists(path):
            start, size = frame["bytes"]
            request = urllib.request.Request(ARCHIVE, headers={"User-Agent": "python-client", "Range": f"bytes={start}-{start + size - 1}"})
            with urllib.request.urlopen(request, timeout=60) as reply:
                expected = f"bytes {start}-{start + size - 1}/"
                if reply.status != 206 or not reply.headers.get("Content-Range", "").startswith(expected):
                    raise ValueError(f"Unexpected byte range for frame {name}")
                data = reply.read(size + 1)
            if len(data) != size:
                raise ValueError(f"Wrong size for frame {name}")
            with open(path + ".part", "wb") as fh:
                fh.write(data)
            os.replace(path + ".part", path)


def grey(image):
    return cv2.GaussianBlur(cv2.cvtColor(image, cv2.COLOR_BGR2GRAY).astype(np.float32), (0, 0), 0.8)


class Frame:
    """Fisheye frame in the lidar map (z up)."""

    def __init__(self, folder, name, data, lens):
        self.image = cv2.imread(os.path.join(folder, name + ".jpg"))
        if self.image is None:
            raise ValueError(f"Unreadable frame: {name}")
        self.grey, self.lens = grey(self.image), lens
        self.turn, self.place = np.array(data["R"]).reshape(3, 3), np.array(data["C"])

    def pixels(self, rays):
        """Project camera rays (right, down, forward)."""
        fx, fy, cx, cy, k1, k2, k3, k4 = self.lens
        r = np.hypot(rays[..., 0], rays[..., 1])
        t = np.arctan2(r, rays[..., 2])
        s = t * (1 + k1 * t**2 + k2 * t**4 + k3 * t**6 + k4 * t**8) / np.maximum(r, 1e-9)
        return (fx * rays[..., 0] * s + cx).astype(np.float32), (fy * rays[..., 1] * s + cy).astype(np.float32)


class View:
    """Rectified pinhole view."""

    def __init__(self, frame, data):
        self.frame, self.place = frame, frame.place
        self.turn, self.centre = np.array(data["R"]).reshape(3, 3), np.array(data["centre"])
        x, y = np.meshgrid(np.arange(WIDTH), np.arange(HEIGHT))
        self.image = cv2.remap(frame.image, *frame.pixels(self.rays(x, y) @ frame.turn), cv2.INTER_CUBIC)
        self.grey = grey(self.image)

    def rays(self, x, y):
        """World rays with unit forward depth."""
        flat = [(x + 0.5 - self.centre[0]) / FOCAL, (y + 0.5 - self.centre[1]) / FOCAL, np.ones_like(x, float)]
        return np.stack(flat, -1) @ self.turn.T

    def project(self, points):
        q = (points - self.place) @ self.turn
        return q[..., :2] / q[..., 2:] * FOCAL + self.centre - 0.5


def depth(view, x, y, frames):
    """Return depth or None for an unreliable match."""
    u, v = np.meshgrid(np.arange(-HALF, HALF + 1.0, 2), np.arange(-HALF, HALF + 1.0, 2))
    weight = np.exp(-(u**2 + v**2) / 2 / (HALF / 1.6) ** 2).ravel()
    weight = (weight / weight.sum()).astype(np.float32)
    patch = cv2.remap(view.grey, (x + u).astype(np.float32), (y + v).astype(np.float32), cv2.INTER_LINEAR).ravel()
    patch = patch - patch @ weight
    spread = math.sqrt((patch * patch) @ weight)
    tilt = np.stack([1 / (1 - (a * u + b * v) / FOCAL) for a, b in SLOPES])[..., None]
    rays = (view.rays(x + u, y + v) * tilt).reshape(-1, 3)
    scores = []
    for frame in frames:
        near = np.float32((view.place - frame.place) @ frame.turn), np.float32(rays @ frame.turn)
        px, py = frame.pixels(near[0] + DEPTHS[:, None, None] * near[1])
        value = cv2.remap(frame.grey, px, py, cv2.INTER_LINEAR, borderValue=-1).reshape(len(DEPTHS), len(SLOPES), -1)
        seen = (value >= 0).all(2)
        value = value - (value @ weight)[..., None]
        score = (value * patch) @ weight / np.maximum(np.sqrt((value * value) @ weight) * spread, 3)
        scores.append(np.where(seen, score, -1))
    score = np.sort(scores, axis=0)[-3:].mean(0).max(1)  # best three frames
    i = int(score.argmax())
    return float(DEPTHS[i]) if score[i] > ALIKE else None


def measure(view, pixels, frames, pool):
    found = zip(pixels, pool.map(lambda c: depth(view, *pixels[c], frames), pixels))
    return {c: d for c, d in found if d}


SIDES = ((1, 0), (-1, 0), (0, 1), (0, -1))
CORNERS = ((1, 1), (1, -1), (-1, 1), (-1, -1))


def joined(depths, start, steps):
    """Connected grid cells within the depth threshold."""
    seen, queue = {start}, [start]
    while queue:
        i, j = queue.pop()
        for c in [(i + a, j + b) for a, b in steps]:
            if c in depths and c not in seen and abs(depths[c] / depths[i, j] - 1) < JUMP:
                seen.add(c)
                queue.append(c)
    return seen


def points(view, pixels, depths, cells):
    return np.array([view.place + depths[c] * view.rays(*np.array(pixels[c], float)) for c in sorted(cells)]).reshape(-1, 3)


def around(mark):
    side = range(-CELLS, CELLS + 1)
    return {(i, j): (mark[0] + SPACING * i, mark[1] + SPACING * j) for i in side for j in side}


def inside(outline):
    mask = np.zeros((HEIGHT + 2, WIDTH + 2), np.uint8)
    cv2.fillPoly(mask, [np.array(outline) + 1], 1)
    room = cv2.distanceTransform(mask, cv2.DIST_L2, 5)[1:-1, 1:-1]
    y, x = np.where(room[::PITCH, ::PITCH] > 3)
    return {(int(i), int(j)): (PITCH * int(i), PITCH * int(j)) for i, j in zip(x, y)}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("frames")
    ap.add_argument("--fetch", action="store_true", help="download missing frames")
    ap.add_argument("--check", metavar="GT", default=os.path.join(HERE, "..", "tests", "gt.json"))
    ap.add_argument("--photos", metavar="FOLDER", help="rebuild the photos")
    args = ap.parse_args()
    with open(os.path.join(HERE, "cameras.json")) as fh:
        data = json.load(fh)
    with open(os.path.join(HERE, "..", "instruction.md"), encoding="utf-8") as fh:
        rows = re.findall(r"^\| (T\d+) \| (P\d) \| \((\d+), (\d+)\) \| (B\d) \|$", fh.read(), re.M)
    if args.fetch:
        fetch(args.frames, data["frames"])
    frames = {name: Frame(args.frames, name, item, data["lens"]) for name, item in data["frames"].items()}
    views = {name: View(frames[item["frame"]], item) for name, item in data["views"].items()}
    close = {name: [frames[n] for n in item["close"]] for name, item in data["views"].items()}
    if args.photos:
        os.makedirs(args.photos, exist_ok=True)
        for name, view in views.items():
            options = [cv2.IMWRITE_JPEG_QUALITY, 95, cv2.IMWRITE_JPEG_SAMPLING_FACTOR, cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444]
            if not cv2.imwrite(os.path.join(args.photos, name + ".jpg"), view.image, options):
                raise OSError(f"Cannot write {name}.jpg")

    failed = []
    with ThreadPoolExecutor(min(8, os.cpu_count() or 1)) as pool:
        first = {}
        for name, p, x, y, _ in rows:
            pixels = around((int(x), int(y)))
            depths = measure(views[p], pixels, close[p], pool)
            if not depths:
                raise SystemExit(f"No depth samples for {name}")
            start = min(depths, key=lambda c: (c[0] ** 2 + c[1] ** 2, c))
            first[name] = points(views[p], pixels, depths, joined(depths, start, SIDES))
        landing = {name: views[b].project(first[name]) for name, *_, b in rows}
        with open(args.check) as fh:
            key = json.load(fh)
        if len(rows) != len(first) or sorted(key["stones"]) != sorted(first):
            raise SystemExit("Target names differ")
        for name, p, _, _, b in rows:
            outline = np.array(key["stones"][name]["outline"], np.float32)
            off = np.array([max(0.0, -cv2.pointPolygonTest(outline, tuple(map(float, q)), True)) for q in landing[name]])
            z = (first[name] - views[b].place) @ views[b].turn[:, 2]
            landed = ((z > 0) & (off * z / FOCAL < SLACK)).mean()

            pixels = inside(key["stones"][name]["outline"])
            depths = measure(views[b], pixels, close[b], pool)
            enough = min(len(first[name]), len(depths)) >= FEWEST and key["stones"][name]["photo"] == b
            whole = max((len(joined(depths, c, SIDES + CORNERS)) for c in depths), default=0) / max(1, len(depths))
            second = points(views[b], pixels, depths, depths)
            apart = np.linalg.norm(first[name][:, None] - second[None], axis=2).min(1, initial=9)
            touching = int((apart < SLACK).sum())

            ahead = (second - views[p].place) @ views[p].turn[:, 2]
            back = pool.map(lambda q: depth(views[p], *q, close[p]), views[p].project(second))
            shared = sum(d is not None and abs(d - a) < SLACK for d, a in zip(back, ahead)) / max(1, len(depths))

            good = enough and landed >= LANDED and touching >= TOUCHING and whole >= WHOLE
            if not good:
                failed.append(name)
            x, y = np.median(landing[name], 0)
            print(f"{name}  {p} -> {b} ({x:.0f}, {y:.0f})  landed {landed:.0%} of {len(off)}  touching {touching}  whole {whole:.0%} of {len(depths)}  shared {shared:.0%}{'' if good else '  CHECK'}", flush=True)
    if failed:
        raise SystemExit("Measurement check failed for " + ", ".join(failed))


if __name__ == "__main__":
    main()
