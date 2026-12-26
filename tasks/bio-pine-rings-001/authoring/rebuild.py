"""Recompute gt.json from three independent UruDendro annotation sets."""

import argparse
import hashlib
import json
from math import ceil, floor, fsum, hypot
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "environment/assets"
EXPERTS = ("M", "S", "V")
LABELS = "ABCD"
TOLERANCE = 10


def signed_cross(a, b):
    return a[0] * b[1] - a[1] * b[0]


def subtract(a, b):
    return a[0] - b[0], a[1] - b[1]


def edges(poly):
    return zip(poly, poly[1:] + poly[:1])


def area(poly):
    return abs(fsum(signed_cross(a, b) for a, b in edges(poly))) / 2


def radii(poly, origin, probe):
    """Intersect the infinite O--P line and the polygon, using a half-open crossing rule."""
    v = subtract(probe, origin)
    hits = []
    for first, second in edges(poly):
        a, b = subtract(first, origin), subtract(second, origin)
        if (signed_cross(v, a) > 0) != (signed_cross(v, b) > 0):
            t = signed_cross(a, b) / signed_cross(v, subtract(b, a))
            hits.append(t * hypot(*v))
    neg, pos = sorted(hits)
    if not neg < 0 < pos:
        raise ValueError("Expected one crossing on each side of the pith")
    return -neg, pos


def select(polygons, origin, probe):
    # Sort by enclosed area. Label strings differ between annotators.
    d = hypot(*subtract(probe, origin))
    rings = sorted(polygons, key=area)
    locations = [radii(poly, origin, probe)[1] for poly in rings]
    index, = [i for i in range(1, len(rings)) if locations[i - 1] < d < locations[i]]
    return rings[index - 1:index + 1]


def extract(archive, probes):
    with ZipFile(archive) as z:
        selected = {}
        for name in EXPERTS:
            source = json.loads(z.read(f"ring_annotations/L02b-{name}.json"))
            polys = [s["points"] for s in source["shapes"]]
            selected[name] = {
                k: select(polys, probes["center"], probes["points"][k]) for k in LABELS
            }
    return selected


def derive(layers, probes):
    origin = probes["center"]
    areas = {}
    intervals = {}
    for label in LABELS:
        point = probes["points"][label]
        distance = hypot(*subtract(point, origin))
        areas[label] = []
        midpoints = []
        for name in EXPERTS:
            inner, outer = layers[name][label]
            r1, s1 = radii(inner, origin, point)
            r2, s2 = radii(outer, origin, point)
            if not (s1 < distance < s2 and r1 < r2):
                raise ValueError("Incorrect bracketing")
            areas[label].append(area(outer) - area(inner))
            midpoints.append((r1 + r2) / 2)
        lo = ceil(max(midpoints) - TOLERANCE)
        hi = floor(min(midpoints) + TOLERANCE)
        if lo > hi:
            raise ValueError("No consensus interval")
        intervals[label] = [lo, hi]
        print(label, "areas", areas[label], "midpoints", midpoints)
    order = sorted(LABELS, key=lambda k: min(areas[k]))
    if any(max(areas[a]) >= min(areas[b]) for a, b in zip(order, order[1:])):
        raise ValueError("Overlapping area ranges")
    return {"order": "".join(order), "ranges": intervals}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--archive", type=Path, help="optional original ring_annotations.zip")
    parser.add_argument("--write", action="store_true", help="regenerate the compact reference")
    args = parser.parse_args()
    scan = ASSETS / "scan.png"
    if hashlib.sha256(scan.read_bytes()).hexdigest() != "081d81333daedae4219f8d05c8ff0bd760841c3769217dfb98a0a087551b2c68":
        raise ValueError("Unexpected scan")
    probes = json.loads((ASSETS / "probes.json").read_text())
    layers = json.loads(Path(__file__).with_name("contours.json").read_text())
    if args.archive and extract(args.archive, probes) != layers:
        raise ValueError("Archive and selected contours disagree")
    result = derive(layers, probes)
    target = ROOT / "tests/gt.json"
    if args.write:
        target.write_text(json.dumps(result, indent=2) + "\n")
    if json.loads(target.read_text()) != result:
        raise ValueError("Ground truth mismatch")
    print("Verified", result)


if __name__ == "__main__":
    main()
