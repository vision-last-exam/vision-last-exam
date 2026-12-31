#!/usr/bin/env python3
"""Build the photographs and the key from USDA NAIP photographs and USGS 3DEP lidar elevation.

Requires NumPy, OpenCV, SciPy and Rasterio.
"""
import argparse
import csv
import json
import os
import time
import urllib.request

os.environ.update(OPENCV_LOG_LEVEL="ERROR", GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", GDAL_HTTP_USERAGENT="python-client",
                  GDAL_HTTP_MAX_RETRY="4", GDAL_HTTP_RETRY_DELAY="2")
import cv2  # noqa: E402
import numpy as np  # noqa: E402
import rasterio  # noqa: E402
from rasterio.enums import Resampling  # noqa: E402
from rasterio.vrt import WarpedVRT  # noqa: E402
from rasterio.windows import Window  # noqa: E402
from scipy.ndimage import map_coordinates  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
PHOTOS = os.path.join(HERE, "..", "environment", "assets")
NAIP = "https://planetarycomputer.microsoft.com/api/stac/v1/collections/naip/items/"
TOKEN = "https://planetarycomputer.microsoft.com/api/sas/v1/token/naip"
ELEVATION = "https://prd-tnm.s3.amazonaws.com/StagedProducts/Elevation/1m/Projects/"
WIDTH = 1600  # metres along a side of a photo, and cells along a side of the elevation grid
TOLERANCE = 1.5  # metres of height
PATCH, SEARCH, NEAR = 45, 10, 160  # half patch, largest shift and reach of the shift between photo and elevation, metres
FAINT = 0.12  # below this the marks on the ground do not run along the contour
REACH, STEP = 6.0, 0.08  # metres of height above and below a drawn shoreline, and between the rows of an unrolled one
PIECE = 100  # metres of shoreline in a piece
SPAN, SHARED, FARTHEST, SAME = 12.0, 4.0, 5.0, 0.5  # metres of height for comparing pieces: unrolled, shared by two, tried and allowed


def download(url, tries=6):
    for left in reversed(range(tries)):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "python-client"}), timeout=60) as reply:
                return json.load(reply)
        except OSError:
            if not left:
                raise
            time.sleep(3)


def cut(source, area, pixels, bands, empty):
    """The part of a map tile inside an area, on the grid of the area."""
    out = np.full((len(bands), pixels, pixels), empty)
    with rasterio.open(source) as tile, WarpedVRT(tile, crs=f"EPSG:{area['epsg']}", resampling=Resampling.bilinear) as warped:
        src = tile if tile.crs.to_epsg() == int(area["epsg"]) else warped
        left, top = ~src.transform * (float(area["easting"]) - WIDTH / 2, float(area["northing"]) + WIDTH / 2)
        span = WIDTH / src.transform.a
        step = span / pixels
        c0, r0, c1, r1 = max(left, 0), max(top, 0), min(left + span, src.width), min(top + span, src.height)
        if c1 - c0 > step and r1 - r0 > step:
            x0, y0, x1, y1 = (int(round(v / step)) for v in (c0 - left, r0 - top, c1 - left, r1 - top))
            method = Resampling.average if step > 1.05 else Resampling.bilinear
            out[:, y0:y1, x0:x1] = src.read(bands, window=Window(c0, r0, c1 - c0, r1 - r0), out_shape=(len(bands), y1 - y0, x1 - x0),
                                            resampling=method, masked=True).filled(empty)
    return out


def photograph(area, items, pixels, bands=(3, 2, 1)):
    """A north-up photograph joined from NAIP tiles."""
    token, out = download(TOKEN)["token"], None
    for item in items.split():
        part = cut(download(NAIP + item)["assets"]["image"]["href"] + "?" + token, area, pixels, bands, np.uint8(0))
        out = part if out is None else np.where(out[:3].max(0) > 0, out, part)
    return out.transpose(1, 2, 0)


def elevation(area):
    out = np.full((WIDTH, WIDTH), np.nan, np.float32)
    for name in area["elevation_tiles"].split():
        part = cut(f"{ELEVATION}{name}.tif", area, WIDTH, [1], np.float32(np.nan))[0]
        out = np.where(np.isnan(out), part, out)
    if not np.isfinite(out).all():
        raise ValueError(f"Missing elevation for {area['photo']}")
    return out


def blur(image, width):
    return cv2.GaussianBlur(np.float32(image), (0, 0), width)


def at(grid, points):
    points = np.atleast_2d(points)
    return map_coordinates(grid, [points[:, 1], points[:, 0]], order=1, mode="nearest")


def north_up(point, area):
    """Pixel of a photo as it lies in the north-up photograph."""
    x, y = point
    for _ in range(-int(area["quarter_turns"]) % 4):
        x, y = y, int(area["pixels"]) - 1 - x
    return np.array([x, y], float)


class Fit:
    """Shift, in metres, that lays the elevation grid onto the photograph."""

    def __init__(self, photo, height):
        def detail(v):
            return blur(v, 1.2) - blur(v, 12)

        ground = blur(height, 1.2)
        gy, gx = np.gradient(ground)
        tilt = np.sqrt(1 + gx ** 2 + gy ** 2)
        seen = detail(cv2.resize(np.float32(cv2.cvtColor(photo, cv2.COLOR_BGR2GRAY)), (WIDTH, WIDTH), interpolation=cv2.INTER_AREA))
        self.seen = seen / (np.sqrt(blur(seen ** 2, 25)) + 1)
        parts = np.stack([detail(-gx / tilt), detail(-gy / tilt), detail(1 / tilt)], -1)
        use = (np.hypot(gx, gy) > 0.05) & (ground > ground.min() + 0.3)
        self.shaded = np.float32(parts @ np.linalg.lstsq(parts[use], self.seen[use], rcond=None)[0])
        self.height = height
        spots = np.arange(75, WIDTH - 75, 90)
        self.whole = self.peak([(x, y) for y in spots for x in spots])

    def peak(self, spots):
        total, count, room = 0, 0, PATCH + SEARCH
        for x, y in spots:
            if min(x, y) < room + 3 or max(x, y) > WIDTH - room - 3:
                continue
            patch = self.height[y - PATCH:y + PATCH, x - PATCH:x + PATCH]
            if np.ptp(patch) < 3 or (patch < self.height.min() + 0.05).mean() > 0.2:
                continue
            total = total + cv2.matchTemplate(self.seen[y - room:y + room, x - room:x + room],
                                              self.shaded[y - PATCH:y + PATCH, x - PATCH:x + PATCH], cv2.TM_CCOEFF_NORMED)
            count += 1
        if not count:
            return self.whole
        i, j = np.unravel_index(int(np.argmax(total)), total.shape)
        if not (0 < i < 2 * SEARCH and 0 < j < 2 * SEARCH):
            return getattr(self, "whole", np.zeros(2))

        def vertex(a, b, c):
            return 0.5 * (a - c) / (a - 2 * b + c)

        return np.array([j - SEARCH + vertex(*total[i, j - 1:j + 2]), i - SEARCH + vertex(*total[i - 1:i + 2, j])])

    def near(self, point):
        """The shift around one place, or that of the whole photo where the two disagree by more than 3.2 m."""
        x, y = np.int64(point)
        steps = range(-NEAR, NEAR + 1, 30)
        shift = self.peak([(x + i, y + j) for j in steps for i in steps])
        return shift if np.hypot(*(shift - self.whole)) < 3.2 else self.whole


def crossing(area, line, fit, ground):
    """Where the water level of P crosses the line, and the stretch of the line within the tolerance."""
    scale = WIDTH / int(area["pixels"])

    def cells(point):
        return (north_up(point, area) + 0.5) * scale - 0.5

    p, low, high = (np.array([float(line[k + "_x"]), float(line[k + "_y"])]) for k in ("p", "low", "high"))
    start = cells(p) - fit.near(cells(p) - fit.whole)
    level, length = float(at(ground, start)[0]), float(np.hypot(*(high - low)))
    along = np.arange(0, length + 0.01, 0.25)
    points = np.array([cells(low + (high - low) * t / length) for t in along])
    middle = points[int(np.argmin(np.abs(at(ground, points - fit.whole) - level)))]
    points -= fit.near(middle - fit.whole)
    rise = at(ground, points) - level
    right, best = np.abs(rise) <= TOLERANCE, int(np.argmin(np.abs(rise)))
    inside = np.flatnonzero(right)
    if (np.diff(inside) > 1).any() or ((rise[1:] > 0) != (rise[:-1] > 0)).sum() != 1:
        raise ValueError(f"{line['shoreline']} is crossed more than once")
    if (np.maximum.accumulate(rise) - rise).max() > 0.5:
        raise ValueError(f"The ground does not rise along {line['shoreline']}")
    return {"level": level, "start": start, "end": points[best], "best": low + (high - low) * along[best] / length,
            "pass": [round(float(along[i]), 1) for i in (inside[0], inside[-1])], "length": length, "low": -rise[0], "high": rise[-1]}


def shoreline(ground, level, start, end):
    """The contour at one level between two places, one point per metre."""
    fine = cv2.resize(ground, None, fx=4, fy=4, interpolation=cv2.INTER_LINEAR)
    best = None
    for ring in cv2.findContours(np.uint8(fine > level), cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)[0]:
        ring = (ring[:, 0] + 0.5) / 4 - 0.5
        i, j = (int(np.argmin(np.hypot(*(ring - q).T))) for q in (start, end))
        off = np.hypot(*(ring[i] - start)) + np.hypot(*(ring[j] - end))
        if best is None or off < best[0]:
            ways = [np.roll(ring, -i, 0)[:(j - i) % len(ring) + 1], np.roll(ring[::-1], i + 1, 0)[:(i - j) % len(ring) + 1]]
            ways = [w for w in ways if not ((w < 2) | (w > WIDTH - 3)).any()]
            best = off, min(ways, key=len) if ways else None
    way = best[1]
    far = np.r_[0, np.cumsum(np.hypot(*np.diff(way, axis=0).T))]
    even = np.stack([np.interp(np.arange(0, far[-1]), far, way[:, k]) for k in (0, 1)], 1)
    return np.stack([np.convolve(np.pad(even[:, k], 4, "edge"), np.ones(9) / 9, "valid") for k in (0, 1)], 1)


def unrolled(photo, ground, path, level, shifts, reach=REACH):
    """The photo along a shoreline, with height above and below it instead of distance on the vertical axis."""
    gy, gx = np.gradient(blur(ground, 4))
    rows = np.arange(reach, -reach - 1e-9, -STEP)
    x, y = (np.full((len(rows), len(path)), np.nan, np.float32) for _ in range(2))
    for sign in (1, -1):
        place, track, heights = path.copy(), [path.copy()], [at(ground, path)]
        for _ in range(240):
            slope = np.stack([at(gx, place), at(gy, place)], 1)
            place = place + sign * 0.25 * slope / (np.hypot(*slope.T)[:, None] + 1e-6)
            track.append(place)
            heights.append(at(ground, place))
        track, climbed = np.array(track), sign * (np.array(heights) - level)
        top = np.maximum.accumulate(climbed, 0)
        own = np.flatnonzero(rows * sign > 0) if sign > 0 else np.flatnonzero(rows <= 0)
        for k in range(len(path)):
            back = np.flatnonzero(climbed[:, k] < top[:, k] - 0.25)
            end = back[0] if len(back) else len(top)
            where = np.interp(sign * rows[own], top[:end, k] + np.arange(end) * 1e-6, np.arange(end), right=np.nan)
            ok = np.isfinite(where)
            for grid, axis in ((x, 0), (y, 1)):
                grid[own[ok], k] = np.interp(where[ok], np.arange(end), track[:end, k, axis])
    scale = photo.shape[0] / WIDTH
    x, y = ((np.float32(v + shifts[:, k]) + 0.5) * scale - 0.5 for k, v in enumerate((x, y)))
    out = np.float32(cv2.remap(photo, np.nan_to_num(x), np.nan_to_num(y), cv2.INTER_LINEAR))
    out[np.isnan(x)] = np.nan
    return out


def marks(photo, height, shift):
    """Direction of the marks on the ground against the contours: +1 along them, -1 across them, 0 for no direction."""
    size, scale = photo.shape[0], photo.shape[0] / WIDTH

    def gradient(image):
        return cv2.Sobel(image, cv2.CV_32F, 1, 0), cv2.Sobel(image, cv2.CV_32F, 0, 1)

    grey, fine = np.float32(cv2.cvtColor(photo, cv2.COLOR_BGR2GRAY)), 0.7 * scale
    x, y = gradient(blur(grey, fine) - blur(grey, 6 * fine))
    strength = np.sqrt(blur(x * x + y * y, 15 * scale)) + 0.5
    xx, xy, yy = (blur(v, 5 * scale) for v in ((x / strength) ** 2, x * y / strength ** 2, (y / strength) ** 2))
    moved = cv2.warpAffine(blur(height, 2.5), np.float32([[1, 0, shift[0]], [0, 1, shift[1]]]), (WIDTH, WIDTH), borderMode=cv2.BORDER_REPLICATE)
    x, y = gradient(cv2.resize(moved, (size, size), interpolation=cv2.INTER_LINEAR))
    return ((xx - yy) * (x * x - y * y) + 4 * xy * x * y) / ((xx + yy + 1e-6) * (x * x + y * y + 1e-9))


def seen(field, path, shift):
    """Share of a shoreline without marks along it, and the longest such stretch in metres."""
    along = at(field, (path + shift + 0.5) * field.shape[0] / WIDTH - 0.5)
    missing = np.convolve(along, np.ones(15) / 15, "same") < FAINT
    ends = np.flatnonzero(np.diff(np.r_[0, missing, 0]))
    return missing.mean(), int(max(ends[1::2] - ends[::2], default=0))


def averaged(strip):
    """An unrolled photo averaged along the shoreline, each height against the heights around it, in units of the local contrast."""
    grey = strip @ np.float32([0.114, 0.587, 0.299])
    known = np.float32(np.isfinite(grey))
    grey = np.nan_to_num(grey)

    def mean(values, along, up):
        return cv2.GaussianBlur(values, (0, 0), sigmaX=along, sigmaY=up / STEP) / (cv2.GaussianBlur(known, (0, 0), sigmaX=along, sigmaY=up / STEP) + 1e-6)

    lines = mean(grey, 10, 0.06) - mean(grey, 10, 1.5)
    lines /= np.sqrt(mean(lines ** 2 * known, 40, 2)) + 1.2
    lines[known == 0] = np.nan
    return lines


def level(lines):
    """Height at which the lines of each piece of a shoreline fit those of all pieces not next to it, in metres from the same height."""
    def mean(values, axis):
        count = np.isfinite(values).sum(axis)
        return np.nansum(values, axis) / np.where(count, count, np.nan).astype(np.float32)

    pieces, off = [], []
    for i in np.linspace(0, lines.shape[1] - PIECE, lines.shape[1] // PIECE).astype(int):
        part = lines[:, i:i + PIECE]
        pieces.append(np.where(np.isfinite(part).mean(1) > 0.5, mean(part, 1), np.nan))
    for i, piece in enumerate(pieces):
        others = mean([p for j, p in enumerate(pieces) if abs(i - j) > 1], 0)
        scores = {}
        for d in range(-int(FARTHEST / STEP), int(FARTHEST / STEP) + 1):
            a, b = piece[max(0, d):len(piece) + min(0, d)], others[max(0, -d):len(piece) - max(0, d)]
            both = np.isfinite(a) & np.isfinite(b)
            if both.sum() >= SHARED / STEP:
                scores[d] = np.corrcoef(a[both], b[both])[0, 1]
        off.append(abs(max(scores, key=scores.get)) * STEP if scores else np.nan)
    return np.array(off)


def waterline(area, height):
    """Height of the ground along the edge of the water in an earlier photograph: median and share within 0.5, 1 and 1.5 m."""
    photo = blur(photograph(area, area["earlier_naip_items"], WIDTH, (3, 2, 1, 4)), 1.1)
    index = np.uint8(np.clip(((photo[..., 1] - photo[..., 3]) / (photo[..., 1] + photo[..., 3] + 8) + 1) * 127.5, 0, 255))
    wet = cv2.threshold(index, 0, 1, cv2.THRESH_BINARY + cv2.THRESH_OTSU)[1]
    for step, width in ((cv2.MORPH_OPEN, 7), (cv2.MORPH_CLOSE, 5)):
        wet = cv2.morphologyEx(wet, step, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (width, width)))
    _, label, stats, _ = cv2.connectedComponentsWithStats(wet)
    lake = np.isin(label, np.flatnonzero(stats[:, 4] > WIDTH ** 2 / 100)[1:])
    rim = (cv2.dilate(np.uint8(lake), np.ones((3, 3), np.uint8)) > 0) & ~lake
    rim[:20] = rim[-20:] = rim[:, :20] = rim[:, -20:] = False
    edge = np.argwhere(rim)[:, ::-1].astype(float)
    ground, (gy, gx) = blur(height, 1), np.gradient(blur(height, 2))
    some, shift, least = edge[::max(1, len(edge) // 3000)], np.zeros(2), np.inf
    for step, reach in ((3, 18), (1, 3)):  # the earlier photos lie up to 10 m off
        for move in [shift + (dx, dy) for dx in range(-reach, reach + 1, step) for dy in range(-reach, reach + 1, step)]:
            levels = at(ground, some + move)
            spread = np.median(np.abs(levels - np.median(levels)))
            if spread < least:
                least, shift = spread, move
    slope = np.hypot(at(gx, edge + shift), at(gy, edge + shift))
    levels = at(ground, edge + shift)[(slope > 0.04) & (slope < 0.5)]
    off = np.abs(levels - np.median(levels))
    return [round(float(np.median(levels)), 1)] + [round(float((off <= t).mean()), 2) for t in (0.5, 1, 1.5)]


def drawing(area, photo, ground, found):
    """The photo and the shaded relief with the shorelines, above every shoreline unrolled, plain and averaged along it."""
    turns, size, panel = int(area["quarter_turns"]), photo.shape[0], 1000
    gy, gx = np.gradient(ground)
    relief = np.uint8(np.clip(150 - 160 * (gx + gy) / np.sqrt(1 + gx ** 2 + gy ** 2), 0, 255))
    views = [cv2.resize(np.rot90(v, turns).copy(), (panel, panel), interpolation=cv2.INTER_AREA) for v in (photo, cv2.cvtColor(relief, cv2.COLOR_GRAY2BGR))]
    out = []
    for name, line, c, path, shifts in found:
        for view, moved in zip(views, (path + shifts, path)):
            points = (moved + 0.5) / WIDTH - 0.5
            for _ in range(turns):
                points = np.stack([points[:, 1], -points[:, 0]], 1)
            cv2.polylines(view, [np.int32(np.round((points + 0.5) * panel))], False, (0, 0, 255), 1, cv2.LINE_AA)
        p, low, high = ([int(float(line[k + a]) * panel / size) for a in ("_x", "_y")] for k in ("p", "low", "high"))
        cv2.circle(views[0], p, 6, (0, 0, 255), 2)
        cv2.line(views[0], low, high, (0, 255, 255), 2, cv2.LINE_AA)
        cv2.putText(views[0], name, (p[0] + 10, p[1] - 8), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
        strip = unrolled(photo, ground, path, c["level"], shifts)
        lines, empty = averaged(strip), np.isnan(strip).any(2)
        colour = cv2.cvtColor(np.uint8(np.nan_to_num(strip)), cv2.COLOR_BGR2LAB)
        colour[..., 0] = cv2.createCLAHE(3, (2, 24)).apply(colour[..., 0])
        colour = cv2.cvtColor(colour, cv2.COLOR_LAB2BGR)
        grey = cv2.cvtColor(np.uint8(np.clip(128 + 55 * np.nan_to_num(lines), 0, 255)), cv2.COLOR_GRAY2BGR)
        for i in range(0, strip.shape[1], 2 * panel):
            for band in (colour, grey):
                band[empty] = 0
                row = np.zeros((band.shape[0] + 6, 2 * panel + 6, 3), np.uint8)
                part = band[:, i:i + 2 * panel]
                row[6:, :part.shape[1]] = part
                row[6 + band.shape[0] // 2, :part.shape[1]:16] = (0, 0, 255)
                if band is colour and i == 0:
                    cv2.putText(row, name, (6, 26), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
                out.append(row)
    return np.vstack([np.hstack([views[0], np.zeros((panel, 6, 3), np.uint8), views[1]])] + out)


def rows(name):
    with open(os.path.join(HERE, name), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--fetch", metavar="FOLDER", help="rebuild the photographs")
    ap.add_argument("--write", metavar="FILE", help="write the key")
    ap.add_argument("--draw", metavar="FOLDER", help="draw the evidence")
    ap.add_argument("--check", metavar="FILE", help="compare the key and repeat the checks in README.md")
    args = ap.parse_args()
    areas, key = {a["photo"]: a for a in rows("areas.csv")}, {}
    if args.fetch:
        for name, area in areas.items():
            photo = photograph(area, area["naip_items"], int(area["pixels"]))
            cv2.imwrite(os.path.join(args.fetch, f"{name}.jpg"), np.rot90(photo, int(area["quarter_turns"])).copy(), [cv2.IMWRITE_JPEG_QUALITY, 88])
    if not (args.write or args.draw or args.check):
        return
    for name, area in areas.items():
        height = elevation(area)
        ground = blur(height, 1)
        photo = np.rot90(cv2.imread(os.path.join(PHOTOS, f"{name}.jpg")), -int(area["quarter_turns"])).copy()
        fit, found = Fit(photo, height), []
        for line in rows("lines.csv"):
            if line["shoreline"][0] != name:
                continue
            c = crossing(area, line, fit, ground)
            key[line["shoreline"]] = {"start": [int(line["low_x"]), int(line["low_y"])], "end": [int(line["high_x"]), int(line["high_y"])], "pass": c["pass"]}
            path = shoreline(ground, c["level"], c["start"], c["end"])
            stops = np.arange(0, len(path), 100)
            near = np.array([fit.near(path[i]) for i in stops])
            found.append((line["shoreline"], line, c, path, np.stack([np.interp(np.arange(len(path)), stops, near[:, k]) for k in (0, 1)], 1)))
        if args.draw:
            cv2.imwrite(os.path.join(args.draw, f"{name}.jpg"), drawing(area, photo, ground, found), [cv2.IMWRITE_JPEG_QUALITY, 85])
        if args.check:
            field, (gy, gx) = marks(photo, height, fit.whole), np.gradient(blur(height, 2))
            for shore, _, c, path, shifts in found:
                faint, gap = seen(field, path, fit.whole)
                off = level(averaged(unrolled(photo, ground, path, c["level"], shifts, SPAN)))
                steep = [float(np.hypot(at(gx, q), at(gy, q))[0]) for q in (c["start"], c["end"])]
                window = c["pass"][1] - c["pass"][0]
                print(f"| {shore} | {len(path) / 1000:.1f} km | {np.hypot(*(path[0] - path[-1])) / 1000:.1f} km | {(off <= SAME).sum()} of {len(off)} | {off[0]:.1f} m, {off[-1]:.1f} m | {faint:.0%} | {gap} m | {steep[0]:.2f}, {steep[1]:.2f} |",
                      f"{c['low']:.0f} m, {c['high']:.0f} m | {window * WIDTH / int(area['pixels']):.0f} m | {window / c['length']:.0%} |", c["best"].round().astype(int).tolist(), flush=True)
            print(name, "shift", fit.whole.round(1).tolist(), "earlier water edge", *waterline(area, height), flush=True)
    if args.write:
        with open(args.write, "w", encoding="utf-8") as f:
            f.write(json.dumps({"reach": 10, "lines": key}, indent=1) + "\n")
    if args.check:
        with open(args.check, encoding="utf-8") as f:
            old = json.load(f)
        if old != {"reach": 10, "lines": key}:
            raise SystemExit("The stored key differs from the survey.")
        print("Key verified.")


if __name__ == "__main__":
    main()
