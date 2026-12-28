"""Rebuild the turnout register from published tracks and a frozen selection."""

import argparse
from collections import Counter, defaultdict
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image, ImageOps
from scipy.interpolate import CubicHermiteSpline, PchipInterpolator, interp1d
from scipy.ndimage import gaussian_filter1d, map_coordinates
from scipy.optimize import brentq

HERE = Path(__file__).resolve().parent
TASK = HERE.parents[1]
ASSETS = TASK / "environment" / "assets"
GT = TASK / "tests" / "gt.json"
SEASONS = {1: "summer", 2: "winter", 3: "fall", 4: "spring"}

if not __debug__:
    raise RuntimeError("Run this audit without -O so its assertions are enabled.")


def load(path):
    return json.loads(path.read_bytes())


def save(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes((json.dumps(obj, indent=2) + "\n").encode("utf-8"))


def linear(u, z):
    return interp1d(u, z, bounds_error=False, fill_value="extrapolate")


def steffen(u, z):
    h = np.diff(u)
    s = np.diff(z) / h
    p = (s[:-1] * h[1:] + s[1:] * h[:-1]) / (h[:-1] + h[1:])
    t = (np.sign(s[:-1]) + np.sign(s[1:])) * np.minimum(
        np.abs(s[:-1]), np.minimum(abs(s[1:]), 0.5 * abs(p))
    )
    return CubicHermiteSpline(u, z, np.r_[s[0], t, s[-1]])


def limited(u, z):
    s = np.diff(z) / np.diff(u)
    t = (z[2:] - z[:-2]) / (u[2:] - u[:-2])
    q = np.sign(s[1:]) * np.minimum(
        np.minimum(np.abs(s[:-1]), np.abs(s[1:])), np.abs(t)
    )
    q[s[:-1] * s[1:] <= 0] = 0
    return CubicHermiteSpline(u, z, np.r_[s[0], q, s[-1]])


def curves(ref, src, interp=PchipInterpolator):
    switch = src["switch"]
    assert switch["kind"] == "fork" and switch["direction"] in ("left", "right")
    a, b = src["tracks"][ref["ego"]], src["tracks"][ref["alternate"]]
    assert a["relative position"] == "ego"
    routes = (a, b) if switch["direction"] == "left" else (b, a)
    fs = []
    for route in routes:
        for side in ("left", "right"):
            pts = route[side + " rail"]["points"]
            # One x per scanline. At tied rows use the last published control.
            d = {p["y"]: p["x"] for p in pts}
            ys = np.array(sorted(d), float)
            xs = np.array([d[y] for y in ys], float)
            fs.append(interp(ys, xs))
    return fs


def crossing(fs, src):
    """Walk away from the near switch marker until the two inner rails cross."""
    lo, hi = sorted(p["y"] for p in src["switch"]["marks"])
    y = np.arange(hi - 2, lo - 50, -1)

    def difference(t):
        return fs[1](t) - fs[2](t)

    pos = np.flatnonzero(np.diff(np.sign(difference(y))))
    q = y[pos[0]]
    yc = brentq(difference, q - 1, q)
    assert max(f.x[0] for f in fs) <= yc <= min(f.x[-1] for f in fs)
    return round(float(fs[1](yc))), round(yc)


def image_check(xs, ys, img):
    """Measure local ridge or trough shifts given the published trajectory."""
    grid = np.arange(-10, 11)
    xx = xs[:, :, None] + grid
    yy = np.broadcast_to(ys[None, :, None], xx.shape)
    samples = map_coordinates(img, [yy, xx], order=1)
    z = gaussian_filter1d(np.mean(samples, axis=1), sigma=1.0, axis=1)
    w = np.arange(-6, 7)
    scores = np.max(
        [
            abs(z[:, w + 10] - 0.5 * (z[:, w + 10 + h] + z[:, w + 10 - h]))
            for h in [2, 3, 4]
        ],
        axis=0,
    )
    return abs(w[np.argmax(scores, axis=1)])


def validate_manifest(records):
    assert list(records) == [f"F{i:02d}.png" for i in range(1, 50)]
    assert sorted(r["near"] for r in records.values()) == [
        f"N{i:02d}.png" for i in range(1, 50)
    ]
    sites = defaultdict(set)
    for r in records.values():
        season = SEASONS[r["season"]]
        frame = r["frame"]
        assert season not in sites[frame]
        sites[frame].add(season)
        folder = f"L4R_NLB_{season}"
        stem = f"nlb_{season}_{frame:06d}"
        assert r["archive"] == f"{folder}.zip"
        assert r["source"] == f"{folder}/images/{stem}.png"
        assert r["annotations"] == f"{folder}/annotations/{stem}.json"
        assert type(r["flip"]) is bool
        for x0, y0, x1, y1 in (r["crop_xyxy"], r["near_crop"]):
            assert 0 <= x0 < x1 <= 1920 and 0 <= y0 < y1 <= 1080
    assert Counter(map(len, sites.values())) == {2: 6, 3: 7, 4: 4}
    assert sum(r["flip"] for r in records.values()) == 26


def from_originals(root, records, destination):
    """Read only selected archive members. The selection fixes the random draws."""
    sources = {}
    images = {}
    for name, r in records.items():
        annotation = load(root / r["annotations"])
        sources[name] = {
            "switch": annotation["switches"][r["switch"]],
            "tracks": {t: annotation["tracks"][t] for t in (r["ego"], r["alternate"])},
        }
        with Image.open(root / r["source"]) as raw:
            assert raw.size == (1920, 1080)
            mono = raw.convert("L")
        images[name] = mono.crop(r["crop_xyxy"])
        near = mono.crop(r["near_crop"])
        images[r["near"]] = ImageOps.mirror(near) if r["flip"] else near
    # Saving in filename order avoids encoding the pairing in creation order.
    for name, tile in sorted(images.items()):
        Image.fromarray(np.asarray(tile)).save(destination / name)
    return sources


def derive(records, sources, assets):
    groups = {}
    errors, gaps, peaks, xdeviation, anchors = [], [], [], [], []
    assert set(records) == set(sources)
    for name, r in records.items():
        src = sources[name]
        frame = int(Path(r["source"]).stem.split("_")[-1])
        side = src["switch"]["direction"]
        site = groups.setdefault(frame, {"open_side": side, "surveys": {}})
        assert side == site["open_side"]
        x0, y0, x1, y1 = r["crop_xyxy"]
        assert x1 - x0 == 430 and y1 - y0 == 225
        nx, ny, n1, m1 = r["near_crop"]
        assert n1 - nx == 432 and m1 - ny == 298 and ny - y1 == 17
        toe = max(p["y"] for p in src["switch"]["marks"])
        assert ny <= toe < m1
        with Image.open(assets / r["near"]) as near:
            assert near.size == (432, 298) and near.mode == "L"
        with Image.open(assets / name) as far:
            assert far.size == (430, 225) and far.mode == "L"
            img = np.asarray(far, float)
        variants = [
            curves(r, src, m) for m in (PchipInterpolator, linear, steffen, limited)
        ]
        fs = variants[0]
        a, b = fs[:2] if side == "left" else fs[2:]
        anchors.append(min(216 + nx - a(290 + ny), b(290 + ny) - 216 - nx))
        cx, cy = crossing(fs, src)
        point = [cx - x0, cy - y0]
        ex, ey = crossing(variants[1], src)
        xdeviation.append(np.hypot(ex - cx, ey - cy))
        assert 0 <= point[0] < 430 and 0 <= point[1] < 225
        assert len(r["rows"]) in (1, 2)
        assert r["rows"][-1] > point[1]
        if len(r["rows"]) == 2:
            assert r["rows"][0] < point[1]
        rows = []
        for y in r["rows"]:
            assert 4 <= y < 221
            assert all(f.x[0] <= y + y0 - 4 <= y + y0 + 4 <= f.x[-1] for f in fs)
            val = np.array([[f(y + y0) - x0 for f in fns] for fns in variants])
            errors.extend(np.max(abs(val - val[:1]), axis=0))
            assert list(np.argsort(val[0])) == (
                [0, 1, 2, 3] if y < point[1] else [0, 2, 1, 3]
            )
            gaps.append(np.min(np.diff(np.sort(val[0]))))
            row = np.rint(val[0]).astype(int).tolist()
            assert all(0 <= x < 430 for x in row)
            rows.append(row)
            ys = y + np.arange(-4, 5)
            xs = np.array([f(ys + y0) - x0 for f in fs])
            peaks.extend(image_check(xs, ys, img))
        site["surveys"][name] = {
            "near": r["near"],
            "flip": r["flip"],
            "crossing": point,
            "rails": rows,
        }
    assert min(anchors) > 0
    assert (len(groups), len(records), len(gaps), len(errors)) == (17, 49, 85, 340)
    print("Recomputed 17 turnouts, 49 exposures, 85 rows and 340 rail positions")
    print("Minimum distance from the approach anchor to a running rail", min(anchors))
    print("Max crossing discrepancy vs linear", max(xdeviation))
    print("Min adjacent spacing", min(gaps))
    print(
        "Interpolation differences, median, 95th and max",
        np.percentile(errors, [50, 95, 100]),
    )
    print(
        "Local ridge shifts, median, 95th and max", np.percentile(peaks, [50, 95, 100])
    )
    return list(groups.values())


def replay(source, out):
    out.mkdir(parents=True, exist_ok=False)
    records = load(HERE / "records.json")
    validate_manifest(records)
    inputs = out / "environment" / "assets"
    inputs.mkdir(parents=True)
    save(inputs / "rows.json", {name: r["rows"] for name, r in records.items()})
    if source is None:
        sources = load(HERE / "rail_points.json")
        image_root = ASSETS
    else:
        sources = from_originals(source, records, inputs)
        image_root = inputs
    rebuilt = derive(records, sources, image_root)
    save(out / "tests" / "gt.json", rebuilt)
    for path in inputs.iterdir():
        os.utime(path, (946684800, 946684800))
    # The grading key and frozen survey rows are read only for the final comparison.
    assert rebuilt == load(GT), "Recomputed reference differs from tests/gt.json"
    assert load(inputs / "rows.json") == load(ASSETS / "rows.json")
    assert sources == load(HERE / "rail_points.json"), "Source annotations differ"
    names = set(records) | {r["near"] for r in records.values()}
    assert {p.name for p in ASSETS.iterdir()} == names | {"rows.json"}
    if source is not None:
        identical = 0
        for name in sorted(names):
            left, right = inputs / name, ASSETS / name
            with Image.open(left) as a, Image.open(right) as b:
                assert a.mode == b.mode == "L" and np.array_equal(a, b), name
                assert not b.info and not b.getexif(), name
            identical += left.read_bytes() == right.read_bytes()
        print(f"98/98 pixel matches, {identical}/98 byte-identical PNG files")
    print("Survey rows and reference match the task")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--source", type=Path, help="Parent of the four extracted L4R_NLB_* folders"
    )
    parser.add_argument(
        "--output", type=Path, help="Keep the rebuilt files in a new directory"
    )
    args = parser.parse_args()
    if args.output:
        if args.source is None:
            parser.error("--output requires --source")
        replay(args.source, args.output)
    else:
        with TemporaryDirectory() as temp:
            replay(args.source, Path(temp) / "turnout-replay")


if __name__ == "__main__":
    main()
