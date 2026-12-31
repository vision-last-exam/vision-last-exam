#!/usr/bin/env python3
"""Build NAIP photographs and check catchments against USGS 3DEP.

Requires NumPy, OpenCV and Numba. Photo export also requires Rasterio.
"""
import argparse
import csv
import json
import math
import os
import sys
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from heapq import heappop, heappush

os.environ.setdefault("OPENCV_LOG_LEVEL", "ERROR")
import cv2  # noqa: E402
import numpy as np  # noqa: E402
from numba import njit  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
PHOTOS = os.path.join(HERE, "..", "environment", "assets")
ELEVATION = "https://elevation.nationalmap.gov/arcgis/rest/services/3DEPElevation/ImageServer/exportImage?"
NAIP = "https://planetarycomputer.microsoft.com/api/stac/v1/collections/naip/items/"
TOKEN = "https://planetarycomputer.microsoft.com/api/sas/v1/token/naip"
SIZE = 2500  # pixels of a photograph, 1 m each
CELL, CELLS, PART = 2, 2200, 550  # metres, cells per side, cells per request
RADIUS, WRONG, POINTS = 60, 0.5, 1000  # radius in metres, error fraction, vertex limit
MOVED, SLID = 0.25, 0.40  # terrain and gauge sensitivity limits
TYPICAL, WEAK, SHARE, STRETCH = 0.60, 0.30, 0.02, 40  # correlation and weak-stretch limits
SHALLOW = ((1, 80), (2, 170))  # fall and maximum low-relief length in metres
BESIDE = ((-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1))  # rows and columns to the neighbouring cells
BRUSH = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (11, 11))  # strips of an area narrower than this are dropped


def download(url, tries=8):
    request = urllib.request.Request(url, headers={"User-Agent": "python-client"})
    for left in reversed(range(tries)):
        try:
            with urllib.request.urlopen(request, timeout=120) as reply:
                return reply.read()
        except OSError:
            if not left:
                raise
            time.sleep(5)


def elevation(area):
    left, top = area["east"] - CELL * CELLS / 2, area["north"] + CELL * CELLS / 2

    def tile(corner):
        x, y = left + corner[1] * CELL, top - corner[0] * CELL
        query = {"bbox": f"{x},{y - PART * CELL},{x + PART * CELL},{y}", "bboxSR": area["epsg"], "imageSR": area["epsg"],
                 "size": f"{PART},{PART}", "format": "tiff", "pixelType": "F32", "interpolation": "RSP_BilinearInterpolation", "f": "image"}
        data = download(ELEVATION + urllib.parse.urlencode(query))
        patch = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_UNCHANGED)
        if patch is None or patch.shape != (PART, PART) or not np.isfinite(patch).all():
            raise ValueError(f"Invalid elevation tile for {area['photo']} at {corner}")
        return patch

    height = np.zeros((CELLS, CELLS))
    corners = [(r, c) for r in range(0, CELLS, PART) for c in range(0, CELLS, PART)]
    with ThreadPoolExecutor(4) as pool:
        for (r, c), part in zip(corners, pool.map(tile, corners)):
            height[r:r + PART, c:c + PART] = part
    return height


@njit
def fill(height):
    """Fill the pits from the border inwards. Returns the filled surface and the cell every cell spills to."""
    rows, cols = height.shape
    level, seen = height.copy().ravel(), np.zeros(rows * cols, np.bool_)
    down, heap, order = np.full(rows * cols, -1), [(0.0, 0, 0)][:0], 0
    for r in range(rows):
        for c in range(cols):
            if r in (0, rows - 1) or c in (0, cols - 1):
                seen[r * cols + c] = True
                heappush(heap, (level[r * cols + c], order, r * cols + c))
                order += 1
    while heap:
        _, _, i = heappop(heap)
        for dr, dc in BESIDE:
            r, c = i // cols + dr, i % cols + dc
            j = r * cols + c
            if 0 <= r < rows and 0 <= c < cols and not seen[j]:
                seen[j], down[j], level[j] = True, i, max(level[j], level[i])
                heappush(heap, (level[j], order, j))
                order += 1
    return level, down


@njit
def drain(height):
    """The cell every cell drains to: its steepest lower neighbour on the filled surface."""
    rows, cols = height.shape
    level, down = fill(height)
    for r in range(1, rows - 1):
        for c in range(1, cols - 1):
            i, steepest = r * cols + c, 0.0
            for dr, dc in BESIDE:
                j = i + dr * cols + dc
                slope = (level[i] - level[j]) / math.hypot(dr, dc)
                if slope > steepest:
                    steepest, down[i] = slope, j
    return down


@njit
def upstream(down):
    """Number of cells that drain through every cell."""
    inflow, count = np.zeros(down.size, np.int64), np.ones(down.size, np.int64)
    for j in down:
        if j >= 0:
            inflow[j] += 1
    for start in np.flatnonzero(inflow == 0):
        i = start
        while down[i] >= 0:
            count[down[i]] += count[i]
            inflow[down[i]] -= 1
            if inflow[down[i]]:
                break
            i = down[i]
    return count


@njit
def carry_up(down, answer):
    """Give every cell the value of the first marked cell below it; 0 where the flow meets none."""
    for start in range(down.size):
        i, n = start, 0
        while answer[i] < 0 and down[i] >= 0:
            i = down[i]
        n, i = max(answer[i], 0), start
        while answer[i] < 0:
            answer[i] = n
            if down[i] < 0:
                break
            i = down[i]
    return answer


def ground(area, x, y):
    """Pixel of the photograph -> metres east and north of its centre."""
    t, u, v = math.radians(area["turn"]), x + 0.5 - SIZE / 2, y + 0.5 - SIZE / 2
    return u * math.cos(t) + v * math.sin(t), u * math.sin(t) - v * math.cos(t)


def position(area, point):
    """Row and column on the grid, with fractions."""
    e, n = ground(area, *point)
    return CELLS / 2 - n / CELL, CELLS / 2 + e / CELL


def pixels(area):
    """Pixel of every cell, and how deep it lies inside the photograph (negative outside)."""
    row, col = np.divmod(np.arange(CELLS ** 2), CELLS)
    e, n, t = (col + 0.5) * CELL - CELL * CELLS / 2, CELL * CELLS / 2 - (row + 0.5) * CELL, math.radians(area["turn"])
    x, y = e * math.cos(t) + n * math.sin(t) + SIZE / 2 - 0.5, e * math.sin(t) - n * math.cos(t) + SIZE / 2 - 0.5
    return x, y, np.minimum(np.minimum(x, SIZE - 1 - x), np.minimum(y, SIZE - 1 - y))


def around(area, point, metres):
    """All cells that lie at least partly within `metres` of a point."""
    row, col = position(area, point)
    reach, cells = int(metres / CELL) + 1, []
    for r in range(int(row) - reach, int(row) + reach + 1):
        for c in range(int(col) - reach, int(col) + reach + 1):
            if math.hypot(max(r - row, row - r - 1, 0), max(c - col, col - c - 1, 0)) * CELL < metres:
                cells.append(r * CELLS + c)
    return cells


def stand(area, count, gauge):
    """The gauge stands on the largest stream within 12 m of its position."""
    return max(around(area, gauge, 12), key=lambda i: count[i])


def drainage(down, at):
    """True for every cell that drains through cell `at`."""
    mark = np.full(down.size, -1)
    mark[at] = 1
    return carry_up(down, mark) == 1


def along_channel(down, count, at):
    """Cells of the channel 20 m and 40 m below and above the gauge."""
    beside, cells = [r * CELLS + c for r, c in BESIDE], []
    for onward in (lambda i: down[i], lambda i: max((i + j for j in beside if down[i + j] == i), key=lambda k: count[k])):
        i, gone = at, 0.0
        for metres in (20, 40):
            while gone < metres:
                j = onward(i)
                i, gone = j, gone + CELL * math.dist(divmod(i, CELLS), divmod(j, CELLS))
            cells.append(i)
    return cells


def hollows(height):
    """True where the ground lies in a closed hollow deeper than 0.3 m and covering at least 400 m²."""
    deep = (fill(height)[0].reshape(height.shape) - height > 0.3).astype(np.uint8)
    _, label, stats, _ = cv2.connectedComponentsWithStats(deep, connectivity=8)
    wide = stats[:, cv2.CC_STAT_AREA] * CELL ** 2 >= 400
    wide[0] = False
    return wide[label].ravel()


def in_photo(area, values):
    """Value of the grid cell under every pixel."""
    x, y = np.meshgrid(np.arange(SIZE), np.arange(SIZE))
    row, col = position(area, (x, y))
    return values.reshape(CELLS, CELLS)[row.astype(int), col.astype(int)]


def largest(mask):
    return max(cv2.findContours(mask.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0], key=cv2.contourArea)


def filled(points):
    mask = np.zeros((SIZE, SIZE), np.uint8)
    return cv2.fillPoly(mask, [np.round(points).astype(np.int32)], 1) > 0


def worst_share(a, b, cell=1):
    """Largest share of a circle of RADIUS metres that only one of two areas covers."""
    reach = RADIUS // cell
    down, right = np.ogrid[-reach:reach + 1, -reach:reach + 1]
    disc = (down ** 2 + right ** 2 <= reach ** 2).astype(np.float32)
    return float(cv2.filter2D((a ^ b).astype(np.float32), -1, disc / disc.sum(), borderType=cv2.BORDER_CONSTANT).max())


def terrain_match(area, photo, height):
    """How well the photograph shows the terrain around every second pixel.

    Shading is predicted from the elevation for the light that fits the photograph best. The value is
    the correlation of photograph and shading in a window of 40 m (standard deviation of a Gaussian)."""
    def blur(image, width):
        return cv2.GaussianBlur(image, (0, 0), width)

    def detail(image):
        return blur(image, 1.5) - blur(image, 30)

    half = SIZE // 2
    x, y = np.meshgrid(np.arange(half) * 2 + 0.5, np.arange(half) * 2 + 0.5)
    row, col = position(area, (x, y))
    level = cv2.remap(blur(height.astype(np.float32), 1), (col - 0.5).astype(np.float32), (row - 0.5).astype(np.float32), cv2.INTER_LINEAR)
    right, down = (cv2.Sobel(level, cv2.CV_32F, *way, scale=1 / 16) for way in ((1, 0), (0, 1)))
    steep = np.sqrt(1 + right ** 2 + down ** 2)
    seen = detail(cv2.resize(photo, (half, half), interpolation=cv2.INTER_AREA))
    parts = [detail(part) for part in (right / steep, down / steep, 1 / steep)]
    light = np.linalg.lstsq(np.stack([part[::7, ::7].ravel() for part in parts], 1), seen[::7, ::7].ravel(), rcond=None)[0]
    shade = sum(k * part for k, part in zip(light, parts))
    return blur(seen * shade, 20) / np.sqrt(blur(seen ** 2, 20) * blur(shade ** 2, 20) + 1e-6)


def along(match, mask):
    """Median of the match along an outline, share of weak places and length of the longest weak stretch."""
    line = largest(mask)[:, 0]
    value = match[line[:, 1] // 2, line[:, 0] // 2]
    weak, longest, run = value < WEAK, 0.0, 0.0
    steps = np.hypot(*(np.roll(line, -1, 0) - line).T)
    for poor, step in zip(np.tile(weak, 2), np.tile(steps, 2)):
        run = run + step if poor else 0.0
        longest = max(longest, run)
    return float(np.median(value)), float(weak.mean()), min(longest, float(steps.sum()))


def shallow(area, height, gauge, mask):
    """Longest stretches of an outline from which the ground falls less than 1 m and less than 2 m.

    The fall is the mean over 15 to 35 m from the outline, on the side where it is smaller. The outline
    is followed in steps of 5 m, and the 60 m around the gauge are left out."""
    surface = cv2.GaussianBlur(height.astype(np.float32), (0, 0), 1)

    def level(points):
        row, col = position(area, points.T)
        return cv2.remap(surface, (col - 0.5).astype(np.float32)[None], (row - 0.5).astype(np.float32)[None], cv2.INTER_LINEAR)[0]

    def smooth(values, weights):
        reach = len(weights) // 2
        return np.convolve(np.concatenate([values[-reach:], values, values[:reach]]), weights / weights.sum(), "valid")

    line = largest(mask)[:, 0].astype(float)
    closed = np.vstack([line, line[:1]])
    run = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(closed, axis=0).T))])
    step = np.arange(0, run[-1] - 2.5, 5)
    bell = np.exp(-0.5 * (np.arange(-6, 7) / 3) ** 2)
    line = np.stack([smooth(np.interp(step, run, way), bell) for way in closed.T], 1)
    along_line = np.roll(line, -2, 0) - np.roll(line, 2, 0)
    across = np.stack([-along_line[:, 1], along_line[:, 0]], 1) / np.hypot(*along_line.T)[:, None]
    crest = np.max([level(line + across * k) for k in range(-8, 9, 4)], 0)
    falls = [np.mean([crest - level(line + across * k * side) for k in range(15, 36, 5)], 0) for side in (-1, 1)]
    fall, far = smooth(np.minimum(*falls), np.ones(5)), np.hypot(*(line - gauge).T) > 60
    longest = []
    for metres, _ in SHALLOW:
        best = run = 0
        for low in np.tile((fall < metres) & far, 2):
            run = run + 5 if low else 0
            best = max(best, run)
        longest.append(best)
    return longest


def disturbed(height):
    """The same surface smoothed twice and with broad noise of 0.3 m, 0.5 m and 1 m."""
    rng = np.random.default_rng(1)
    yield cv2.GaussianBlur(height, (0, 0), 1)
    yield cv2.GaussianBlur(height, (0, 0), 2)
    for width, metres in ((3, 0.3), (5, 0.5), (8, 1.0)):
        noise = cv2.GaussianBlur(rng.normal(0, 1, height.shape), (0, 0), width)
        yield height + noise * metres / noise.std()


def photograph(area):
    import rasterio
    from rasterio.enums import Resampling
    from rasterio.windows import from_bounds

    half = 1780
    left, top, token = area["east"] - half, area["north"] + half, json.loads(download(TOKEN))["token"]
    north_up = np.zeros((2 * half, 2 * half, 3), np.uint8)
    for name in area["naip_items"].split():
        with rasterio.open(json.loads(download(NAIP + name))["assets"]["image"]["href"] + "?" + token) as src:
            b = src.bounds
            x0, x1 = max(0, math.ceil(b.left - left)), min(2 * half, math.floor(b.right - left))
            y0, y1 = max(0, math.ceil(top - b.top)), min(2 * half, math.floor(top - b.bottom))
            if x1 <= x0 or y1 <= y0:
                continue
            window = from_bounds(left + x0, top - y1, left + x1, top - y0, src.transform)
            part = src.read([3, 2, 1], window=window, out_shape=(3, y1 - y0, x1 - x0), resampling=Resampling.average).transpose(1, 2, 0)
        view = north_up[y0:y1, x0:x1]
        empty = view.sum(2) == 0
        view[empty] = part[empty]
    x, y = np.meshgrid(np.arange(SIZE), np.arange(SIZE))
    t, u, v = math.radians(area["turn"]), x + 0.5 - SIZE / 2, y + 0.5 - SIZE / 2
    e, n = u * math.cos(t) + v * math.sin(t), u * math.sin(t) - v * math.cos(t)
    return cv2.remap(north_up, (half + e - 0.5).astype(np.float32), (half - n - 0.5).astype(np.float32), cv2.INTER_CUBIC)


def from_brightness(photo, gauge, mask):
    """worst_share() for the best surface made from brightness alone: 24 light directions, two blurs, two dampings."""
    side, best = SIZE // 4, math.inf
    small = cv2.resize(photo, (side, side), interpolation=cv2.INTER_AREA)
    mask = cv2.resize(mask.astype(np.float32), (side, side), interpolation=cv2.INTER_AREA) > 0.5
    down, right = np.meshgrid(np.fft.fftfreq(side), np.fft.fftfreq(side), indexing="ij")
    near = np.zeros((side, side), bool)
    near[max(gauge[1] // 4 - 6, 0):gauge[1] // 4 + 7, max(gauge[0] // 4 - 6, 0):gauge[0] // 4 + 7] = True
    for blur in (2, 5):
        light = cv2.GaussianBlur(small, (0, 0), blur) - cv2.GaussianBlur(small, (0, 0), 80)
        light = np.fft.fft2(np.clip(light / light.std(), -2.5, 2.5))
        for way in np.radians(np.arange(0, 360, 15)):
            slope = right * np.cos(way) + down * np.sin(way)
            for damping in (3e-6, 3e-5):
                flow = drain(np.fft.ifft2(light * -1j * slope / (slope ** 2 + damping)).real)
                mark = np.full(flow.size, -1)
                mark[np.argmax(upstream(flow) * near.ravel())] = 1
                best = min(best, worst_share(carry_up(flow, mark).reshape(side, side) == 1, mask, 4))
    return best


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check")
    ap.add_argument("--write")
    ap.add_argument("--fetch")
    args = ap.parse_args()
    truth, outlines, wrong = None, {}, 0
    if args.check:
        with open(args.check) as fh:
            key = json.load(fh)
        if (key["size"], key["radius"], key["share"], key["most_points"]) != (SIZE, RADIUS, WRONG, POINTS):
            raise SystemExit("Scoring parameters differ")
        truth = key["outlines"]
    with open(os.path.join(HERE, "areas.csv"), newline="") as fh:
        areas = list(csv.DictReader(fh))
    names = [a["photo"] + n for a in areas for n in "123" if a["gauge_" + n]]
    if len(set(names)) != len(names) or (truth is not None and set(names) != set(truth)):
        raise SystemExit("Gauge names differ")
    for area in areas:
        area.update(east=float(area["easting"]), north=float(area["northing"]), turn=float(area["turn"]))
        height = elevation(area)
        flows = [(way, upstream(way)) for way in map(drain, [height, *disturbed(height)])]
        grey = cv2.imread(os.path.join(PHOTOS, area["photo"] + ".jpg"), cv2.IMREAD_GRAYSCALE).astype(np.float32)
        match, within, closed = terrain_match(area, grey, height), pixels(area)[2] > 0, hollows(height)
        for number in "123":
            if not area["gauge_" + number]:
                continue
            name, gauge = area["photo"] + number, [int(v) for v in area["gauge_" + number].split()]
            first, *others = (drainage(down, stand(area, count, gauge)) for down, count in flows)
            mask = filled(largest(cv2.morphologyEx(in_photo(area, first).astype(np.uint8), cv2.MORPH_OPEN, BRUSH)))
            outlines[name] = cv2.approxPolyDP(largest(mask), 1.5, True)[:, 0].tolist()
            moved = max(worst_share(in_photo(area, first), in_photo(area, other)) for other in others)
            down, count = flows[0]
            slid = max(worst_share(in_photo(area, first), in_photo(area, drainage(down, i))) for i in along_channel(down, count, stand(area, count, gauge)))
            typical, share, stretch = along(match, mask)
            gentle = shallow(area, height, gauge, mask)
            flat = from_brightness(grey, gauge, mask)
            problems = [] if first[~within].sum() == 0 else ["drainage area reaches out of the photo"]
            problems += ["contains a closed hollow"] if (first & closed).any() else []
            problems += ["moves with disturbed elevation"] if moved > MOVED else []
            problems += ["depends on where exactly the gauge stands"] if slid > SLID else []
            problems += ["terrain not visible in the photo"] if typical < TYPICAL or share > SHARE or stretch > STRETCH else []
            problems += ["ground too level along the outline"] if any(a > b for a, (_, b) in zip(gentle, SHALLOW)) else []
            problems += ["found from brightness alone"] if flat <= WRONG else []
            problems += ["differs from the key"] if truth is not None and worst_share(mask, filled(np.array(truth[name]))) > 0.1 else []
            wrong += len(problems)
            print(name, f"{first.sum() * CELL ** 2 / 1e4:.0f} ha", f"moved {moved:.0%}", f"slid {slid:.0%}", f"match {typical:.2f}", f"weak {share:.1%}",
                  f"longest {stretch:.0f} m", "shallow {} m, {} m".format(*gentle), f"brightness alone {flat:.0%}", *problems, sep="  ", flush=True)
        if args.fetch:
            os.makedirs(args.fetch, exist_ok=True)
            path = os.path.join(args.fetch, area["photo"] + ".jpg")
            options = [cv2.IMWRITE_JPEG_QUALITY, 90, cv2.IMWRITE_JPEG_SAMPLING_FACTOR, 0x111111]
            if not cv2.imwrite(path, photograph(area), options):
                raise OSError(f"Cannot write {path}")
    if args.write:
        with open(args.write, "w") as fh:
            rows = ",\n  ".join(f"{json.dumps(k)}: {json.dumps(v, separators=(',', ':'))}" for k, v in outlines.items())
            fh.write(f'{{"size": {SIZE}, "radius": {RADIUS}, "share": {WRONG}, "most_points": {POINTS}, "outlines": {{\n  {rows}\n}}}}\n')
    if wrong:
        sys.exit(f"{wrong} checks failed")
    print("all checks passed")


if __name__ == "__main__":
    main()
