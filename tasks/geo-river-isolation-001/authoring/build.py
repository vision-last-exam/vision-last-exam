"""Rebuild the atlas and derive answers from the original hydrographic network."""

import argparse
import collections
import hashlib
import json
import math
import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

N, L, SEED = 14, 1536, 148851
ROOT = 470003050
PALETTE = [(255, 255, 255), (0, 0, 0), (255, 0, 0), (0, 0, 255), (0, 160, 0)]


def network(raw):
    features = json.loads(raw.read_text())["features"]
    payload = json.dumps(
        sorted(features, key=lambda f: f["id"]), sort_keys=True, separators=(",", ":")
    ).encode()
    if (
        hashlib.sha256(payload).hexdigest()
        != "30b385e46fb70f33bdced7822f58fe9e018dfc2a509102ad69c823c0ca285c11"
    ):
        raise ValueError("the archived feature set has changed")
    assert len(features) == 804
    props = {int(f["properties"]["hydroseq"]): f["properties"] for f in features}
    geom = {
        int(f["properties"]["hydroseq"]): np.array(f["geometry"]["coordinates"][0])
        for f in features
    }
    up = collections.defaultdict(list)
    for i in sorted(props):
        down = int(props[i]["dnhydroseq"])
        up[down].append(i)
    members = [ROOT]
    for i in members:
        for j in up[i]:
            assert props[j]["tonode"] == props[i]["fromnode"]
            assert np.array_equal(geom[j][-1], geom[i][0])
            members.append(j)
    assert len(members) == len(set(members)) == 625
    return props, {i: geom[i] for i in members}


def display(geom, seed):
    # Map to an east, south frame and place the grid over the mapped area.
    rng = random.Random(seed)
    shifted = {i: (v - [-83.61, 35.45]) * [81250, -100000] for i, v in geom.items()}
    cloud = np.vstack(list(shifted.values()))
    scale = (N * L - 1000) / np.ptp(cloud, axis=0).max()
    base = np.min(cloud, axis=0)
    offset = np.array(
        [rng.uniform(350, N * L - 350 - s) for s in np.ptp(cloud, axis=0) * scale]
    )
    return {i: (xy - base) * scale + offset for i, xy in shifted.items()}


def pieces(x, y, u, v):
    cuts = [0.0, 1.0]
    for a, b in [(x, u), (y, v)]:
        for j in range(math.floor(min(a, b) / L) + 1, math.floor(max(a, b) / L) + 1):
            cuts.append((j * L - a) / (b - a))
    cuts.sort()
    for a, b in zip(cuts, cuts[1:]):
        mid = (a + b) / 2
        c, r = int((x + mid * (u - x)) // L), int((y + mid * (v - y)) // L)

        def point(t):
            return (
                min(L - 1, max(0, math.floor(x + t * (u - x)) - c * L)),
                min(L - 1, max(0, math.floor(y + t * (v - y)) - r * L)),
            )

        yield (r, c), point(a), point(b), a > 0, b < 1


def atlas(geom, props, seed):
    downstream_nodes = {props[i]["tonode"] for i in geom}
    crossing_id = 0
    strokes = collections.defaultdict(list)
    marks = collections.defaultdict(dict)
    for i, xy in display(geom, seed).items():
        for k, (pt, other) in enumerate(zip(xy, xy[1:])):
            for rc, a, b, enters, exits in pieces(*pt, *other):
                strokes[rc].append((a, b))
                if (
                    not k
                    and props[i]["fromnode"] not in downstream_nodes
                    and not enters
                ):
                    assert a not in marks[rc]
                    marks[rc][a] = i
                if i == ROOT and k == len(xy) - 2 and not exits:
                    marks[rc][b] = 0
                for side, (end, flag) in enumerate([(a, enters), (b, exits)]):
                    if flag:
                        if end in marks[rc] or sum(z in (0, L - 1) for z in end) != 1:
                            raise ValueError("two marks collide or a corner is crossed")
                        if side == 1:
                            crossing_id += 1
                        marks[rc][end] = (-crossing_id, i)
    rng = random.Random(767658)
    order = sorted(strokes)
    rng.shuffle(order)
    coords = {rc: rng.randrange(4) for rc in order}
    return strokes, marks, coords


def gold(props, geom, labels, joins):
    # Direct test for every one-reach closure, including both arms at splits.
    neighbors = collections.defaultdict(list)
    for i in geom:
        a, b = props[i]["fromnode"], props[i]["tonode"]
        neighbors[a].append((i, b))
        neighbors[b].append((i, a))
    assert len(neighbors) == 609
    groups = set()
    redundant = set()
    for blocked in geom:
        stack = [props[ROOT]["tonode"]]
        seen = set(stack)
        for v in stack:
            for edge, u in neighbors[v]:
                if edge != blocked and u not in seen:
                    stack.append(u)
                    seen.add(u)
        if len(seen) == len(neighbors):
            redundant.add(blocked)
        separated = tuple(
            sorted(k for j, k in labels.items() if props[j]["fromnode"] not in seen)
        )
        if len(separated) > 1:
            groups.add(separated)
    assert len(joins) == 420 and all(len(pair) == 2 for pair in joins.values())
    return {
        "basins": sorted(groups),
        "bypasses": sorted(
            pair for (_, reach), pair in joins.items() if reach in redundant
        ),
    }


def render(raw, out, seed):
    props, geom = network(raw)
    strokes, marks, coords = atlas(geom, props, seed)
    labels, records = {}, []
    joins = collections.defaultdict(list)
    n_green = 0
    out.mkdir(exist_ok=True, parents=True)
    for n, (rc, angle) in enumerate(coords.items(), 1):
        tile = Image.new("P", (L, L))
        tile.putpalette([c for color in PALETTE for c in color])
        pen = ImageDraw.Draw(tile)
        # Model small differences in the map scale across successive sheets.
        rng = random.Random(92387 + rc[0] * N + rc[1])
        shifts = [rng.randint(-20, 20) for _ in range(2)]

        def adjust(pt):
            return tuple(
                v + round(s * math.sin(math.pi * v / (L - 1)))
                for v, s in zip(pt, shifts)
            )

        for a, b in strokes[rc]:
            pen.line([adjust(a), adjust(b)], fill=1)
        final = []
        for pt, i in marks[rc].items():
            x, y = adjust(pt)
            pen.point((x, y), fill=4 if isinstance(i, tuple) else 3 if i == 0 else 2)
            for _ in range(angle):
                x, y = y, L - 1 - x
            final.append((y, x, i))
        if angle:
            tile = tile.transpose(
                [
                    None,
                    Image.Transpose.ROTATE_90,
                    Image.Transpose.ROTATE_180,
                    Image.Transpose.ROTATE_270,
                ][angle]
            )
        tile.save(out / f"{n:03}.png", bits=4)
        records.append([*rc, angle])
        for y, x, i in sorted(final):
            if isinstance(i, tuple):
                n_green += 1
                joins[i].append(n_green)
            elif i > 0:
                labels[i] = len(labels) + 1
    assert len(labels) == 226
    return gold(props, geom, labels, joins), records


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--seed", type=int, default=SEED)
    opts = parser.parse_args()
    opts.output.mkdir(parents=True, exist_ok=True)
    gt, records = render(opts.source, opts.output / "assets", opts.seed)
    (opts.output / "gt.json").write_text(json.dumps(gt) + "\n")
    (opts.output / "layout.json").write_text(json.dumps(records) + "\n")
