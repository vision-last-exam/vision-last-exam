#!/usr/bin/env python3
"""Measure where the eight marked points lie in the return photos.

Each point is measured three times: in photos taken near P, in photos taken near B and in the laser map.
The target is the mean of the three positions in B.
Poses in cameras.json use lidar odometry and bundle adjustment tied to that map.
Distances are in metres. Image coordinates are in pixels.
"""
import argparse
import csv
import json
import math
import os
import re
import urllib.request

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
MISSION = "2024-11-11-12-42-47"
REVISION = "af6b6dd6f91696f8ec8c98134e195514834911b2"
ARCHIVE = f"https://huggingface.co/datasets/leggedrobotics/grand_tour_dataset/resolve/{REVISION}/{MISSION}/images/hdr_front.tar"
WIDTH, HEIGHT, FOCAL = 1200, 800, 1300.0
DEPTHS = np.exp(np.arange(math.log(0.8), math.log(7.0), 0.008)).astype(np.float32)
SLOPES = [(a, b) for a in (-1.4, 0, 1.4) for b in (-1.4, 0, 1.4)]
HALF = 7  # patch radius
TOLERANCE = 0.05  # target radius
LIMIT = TOLERANCE / 2  # largest spread and gap allowed
DRIFT = 0.01  # largest distance allowed between the key and a new measurement
BALL = 0.15  # laser points kept around the surface measured near P
BEAM, AROUND, ROUGH = 0.02, 0.03, 0.02  # widths of the laser weights: off the ray, along the surface, off the plane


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

    def ray(self, x, y):
        return self.rays(np.float64(x), np.float64(y))

    def project(self, points):
        q = (points - self.place) @ self.turn
        return q[..., :2] / q[..., 2:] * FOCAL + self.centre - 0.5


def sample(image, x, y):
    """Bilinear samples, -1 outside the image."""
    i, j = np.floor(x).astype(int), np.floor(y).astype(int)
    u, v = x - i, y - j
    inside = (i >= 0) & (j >= 0) & (i < image.shape[1] - 1) & (j < image.shape[0] - 1)
    i, j = i * inside, j * inside
    top = image[j, i] * (1 - u) + image[j, i + 1] * u
    low = image[j + 1, i] * (1 - u) + image[j + 1, i + 1] * u
    return np.where(inside, top * (1 - v) + low * v, -1)


PATCH_X, PATCH_Y = np.meshgrid(np.arange(-HALF, HALF + 1.0, 2), np.arange(-HALF, HALF + 1.0, 2))
WEIGHT = np.exp(-(PATCH_X**2 + PATCH_Y**2) / 2 / (HALF / 1.6) ** 2).ravel()
WEIGHT = (WEIGHT / WEIGHT.sum()).astype(np.float32)


def match(view, x, y, frames, depths, slopes):
    """Mean correlation with the three best frames, for every depth and slope."""
    patch = sample(view.grey, x + PATCH_X, y + PATCH_Y).astype(np.float32).ravel()
    patch = patch - patch @ WEIGHT
    spread = math.sqrt((patch * patch) @ WEIGHT)
    tilt = np.stack([1 / (1 - (a * PATCH_X + b * PATCH_Y) / FOCAL) for a, b in slopes])[..., None]
    rays = (view.rays(x + PATCH_X, y + PATCH_Y) * tilt).reshape(-1, 3)
    scores = []
    for frame in frames:
        start, step = np.float32((view.place - frame.place) @ frame.turn), np.float32(rays @ frame.turn)
        value = sample(frame.grey, *frame.pixels(start + depths[:, None, None] * step)).reshape(len(depths), len(slopes), -1)
        seen = (value >= 0).all(2)
        value = value - (value @ WEIGHT)[..., None]
        score = (value * patch) @ WEIGHT / np.maximum(np.sqrt((value * value) @ WEIGHT) * spread, 3)
        scores.append(np.where(seen, score, -1))
    return np.sort(scores, axis=0)[-3:].mean(0)


def surface(view, x, y, frames):
    """Point and normal of the surface seen at a pixel, searched over all depths."""
    score = match(view, x, y, frames, DEPTHS, SLOPES)
    i, j = np.unravel_index(score.argmax(), score.shape)
    depth, (a, b) = float(DEPTHS[i]), SLOPES[j]
    for width, step in ((0.7, 0.003), (0.35, 0.0012)):
        slopes = [(a + i * width, b + k * width) for i in (-1, 0, 1) for k in (-1, 0, 1)]
        depths = (depth * np.exp(np.arange(-4, 5) * step)).astype(np.float32)
        score = match(view, x, y, frames, depths, slopes)
        i, j = np.unravel_index(score.argmax(), score.shape)
        (a, b), shift = slopes[j], 0.0
        if 0 < i < 8:
            low, top, high = score[i - 1 : i + 2, j]
            shift = 0.5 * (low - high) / min(low - 2 * top + high, -1e-9)
        depth = float(depths[i] * math.exp(shift * step))
    point = view.place + depth * view.ray(x, y)
    right = view.place + depth / (1 - 4 * a / FOCAL) * view.ray(x + 4, y)
    down = view.place + depth / (1 - 4 * b / FOCAL) * view.ray(x, y + 4)
    normal = np.cross(right - point, down - point)
    return point, normal / np.linalg.norm(normal)


def laser_plane(start, ray, cloud):
    """Where a ray meets the laser surface, and the normal there."""
    ray = ray / np.linalg.norm(ray)
    along = (cloud - start) @ ray
    off = np.linalg.norm(cloud - start - along[:, None] * ray, axis=1)
    order = np.argsort(along)
    share = np.cumsum(np.exp(-((off[order] / BEAM) ** 2) / 2))
    first = hit = start + along[order][np.searchsorted(share, share[-1] / 2)] * ray
    for _ in range(40):
        near = np.exp(-((cloud - hit) ** 2).sum(1) / 2 / AROUND**2)
        weight = near
        for _ in range(4):
            centre = weight @ cloud / weight.sum()
            normal = np.linalg.svd((cloud - centre) * np.sqrt(weight)[:, None], full_matrices=False)[2][2]
            weight = near / (1 + ((cloud - centre) @ normal / ROUGH) ** 2)
        last, hit = hit, (hit + start + normal @ (centre - start) / (normal @ ray) * ray) / 2
        if np.linalg.norm(hit - last) < 1e-4 or np.linalg.norm(hit - first) > BALL:
            break
    return hit, normal


def locate(p, b, x, y, near_p, near_b, cloud):
    """Three positions in B, gap between the surfaces seen from P and B, metres per pixel, surface at the mark."""
    ray = p.ray(x, y)
    out, normal = surface(p, x, y, near_p)
    seen, _ = surface(b, *b.project(out), near_b)
    back = p.place + (seen - p.place) @ ray / (ray @ ray) * ray
    laser, flat = laser_plane(p.place, ray, cloud)
    normal = -normal * np.sign(normal @ ray) - flat * np.sign(flat @ ray)
    scale = float((out - b.place) @ b.turn[:, 2]) / FOCAL
    return b.project(np.array([out, back, laser])), float(np.linalg.norm(out - seen)), scale, ((out + laser) / 2, normal)


def read_map(path):
    """Points of a binary PLY file."""
    kinds = {"float": "<f4", "float32": "<f4", "double": "<f8", "uchar": "u1", "uint8": "u1", "ushort": "<u2", "uint": "<u4"}
    with open(path, "rb") as fh:
        lines = [fh.readline().decode("ascii").split()]
        while lines[-1] != ["end_header"]:
            lines.append(fh.readline().decode("ascii").split())
        count = next(int(line[2]) for line in lines if line[:2] == ["element", "vertex"])
        data = np.fromfile(fh, [(line[2], kinds[line[1]]) for line in lines if line[:1] == ["property"]], count)
    return np.stack([data[axis] for axis in "xyz"], 1).astype(float)


def close_up(view, centre, half, size=300):
    """Enlarged crop, and the function from photo to crop pixels."""
    scale = size / 2 / half
    shift = size / 2 - (np.asarray(centre) + 0.5) * scale
    crop = cv2.warpAffine(view.image, np.array([[scale, 0, shift[0] + scale / 2 - 0.5], [0, scale, shift[1] + scale / 2 - 0.5]]), (size, size), flags=cv2.INTER_CUBIC)
    return crop, lambda q: tuple(int(round(v)) for v in (np.asarray(q) + 0.5) * scale + shift - 0.5)


def flat_view(view, middle, normal, half, size=300):
    """Photo projected onto the stone surface, upslope at the top."""
    right = np.cross((0, 0, 1), normal)
    right /= np.linalg.norm(right)
    down = np.cross(right, normal) / np.linalg.norm(normal)
    a = (np.arange(size) + 0.5) * 2 * half / size - half
    spots = view.project(middle + a[None, :, None] * right + a[:, None, None] * down).astype(np.float32)
    return cv2.remap(view.image, spots[..., 0], spots[..., 1], cv2.INTER_CUBIC)


def sheet(path, found):
    """P with the mark | P and B projected onto the stone surface | B with the measured positions. Circles are 5 cm in radius."""
    red, blue, yellow, white, black = (60, 60, 255), (255, 170, 40), (40, 230, 255), (255, 255, 255), (0, 0, 0)
    wide, near = 0.22, 0.15
    rows = []
    for name, (p, b, x, y, spots, scale, (middle, normal)) in found.items():
        first, at = close_up(p, (x, y), wide * FOCAL / float((middle - p.place) @ p.turn[:, 2]))
        last, spot = close_up(b, spots.mean(0), wide / scale)
        tiles = [first, flat_view(p, middle, normal, near), flat_view(b, middle, normal, near), last]
        crosses = [[(at((x, y)), red)], [((150, 150), red)], [((150, 150), red)], [(spot(q), c) for q, c in zip(spots, (red, blue, yellow))]]
        for tile, marks, half in zip(tiles, crosses, (None, near, near, wide)):
            for place, colour in marks:
                cv2.drawMarker(tile, place, black, cv2.MARKER_TILTED_CROSS, 13, 4, cv2.LINE_AA)
                cv2.drawMarker(tile, place, colour, cv2.MARKER_TILTED_CROSS, 12, 2, cv2.LINE_AA)
            for colour, width in ((black, 4), (white, 2)):
                if half:
                    cv2.circle(tile, (150, 150), round(TOLERANCE / half * 150), colour, width, cv2.LINE_AA)
                else:
                    cv2.putText(tile, name, (8, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.7, colour, width, cv2.LINE_AA)
            tile[:2], tile[:, -2:] = 255, 255
        rows.append(np.hstack(tiles))
    half = (len(rows) + 1) // 2
    left, right = np.vstack(rows[:half]), np.vstack(rows[half:])
    cv2.imwrite(path, np.hstack([left, np.full((len(left), 14, 3), 255, np.uint8), right]), [cv2.IMWRITE_JPEG_QUALITY, 90])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("frames")
    ap.add_argument("--fetch", action="store_true", help="download missing frames")
    ap.add_argument("--map", metavar="PLY", help="cut laser.csv from the full laser map")
    ap.add_argument("--check", metavar="GT", default=os.path.join(HERE, "..", "tests", "gt.json"))
    ap.add_argument("--photos", metavar="FOLDER", help="rebuild the photos")
    ap.add_argument("--sheet", metavar="FILE", help="draw the evidence sheet")
    args = ap.parse_args()
    with open(os.path.join(HERE, "cameras.json")) as fh:
        data = json.load(fh)
    with open(os.path.join(HERE, "..", "instruction.md"), encoding="utf-8") as fh:
        rows = re.findall(r"^\| (T\d+) \| (P\d) \| \((\d+), (\d+)\) \| (B\d) \|$", fh.read(), re.M)
    rows = [(name, p, int(x), int(y), b) for name, p, x, y, b in rows]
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

    table = os.path.join(HERE, "laser.csv")
    if args.map:
        cloud = read_map(args.map)
        with open(table, "w", newline="") as fh:
            out = csv.writer(fh, lineterminator="\n")
            out.writerow(["target", "x", "y", "z"])
            for name, p, x, y, _ in rows:
                point, _ = surface(views[p], x, y, close[p])
                out.writerows([name, *(f"{v:.4f}" for v in q)] for q in cloud[np.linalg.norm(cloud - point, axis=1) < BALL])
    laser = {}
    with open(table, newline="") as fh:
        for name, *q in list(csv.reader(fh))[1:]:
            laser.setdefault(name, []).append([float(v) for v in q])

    with open(args.check) as fh:
        key = json.load(fh)
    if sorted(key["points"]) != sorted(name for name, *_ in rows):
        raise SystemExit("Target names differ")
    failed, found = [], {}
    for name, p, x, y, b in rows:
        cloud = np.array(laser[name])
        spots, gap, scale, face = locate(views[p], views[b], x, y, close[p], close[b], cloud)
        found[name] = (views[p], views[b], x, y, spots, scale, face)
        middle = spots.mean(0)
        spread = float(np.linalg.norm(spots - middle, axis=1).max()) * scale
        target = key["points"][name]
        same = target["photo"] == b and math.dist(middle, (target["x"], target["y"])) * scale <= DRIFT and abs(TOLERANCE / scale - target["radius"]) < 0.5
        good = same and max(spread, gap) <= LIMIT
        if not good:
            failed.append(name)
        three = "  ".join(f"({u:.0f}, {v:.0f})" for u, v in spots)
        print(f"{name}  {p} -> {b} ({middle[0]:.1f}, {middle[1]:.1f})  radius {TOLERANCE / scale:.1f}  from {three}  spread {100 * spread:.1f} cm  gap {100 * gap:.1f} cm{'' if good else '  CHECK'}", flush=True)
    if args.sheet:
        sheet(args.sheet, found)
    if failed:
        raise SystemExit("Measurement check failed for " + ", ".join(failed))


if __name__ == "__main__":
    main()
