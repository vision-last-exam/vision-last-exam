"""Measure the three pixel grids without reading answers, labels or source photos."""

import hashlib
import json
from itertools import groupby
from pathlib import Path

from PIL import Image

ASSETS = Path(__file__).resolve().parents[1]/"environment/assets"
WIDTHS = {"A": 25, "B": 25, "C": 54}


def groups(values, cutoff, max_gap=0):
    indices = (i for i, value in enumerate(values) if value >= cutoff)
    runs = []
    for _, group in groupby(enumerate(indices), key=lambda item: item[1] - item[0]):
        xs = [i for _, i in group]
        if runs and xs[0] - runs[-1][1] - 1 <= max_gap:
            runs[-1][1] = xs[-1]
        else:
            runs.append([xs[0], xs[-1]])
    return runs


def measure(key, cols):
    path = ASSETS/(key + ".png")
    data = path.read_bytes()
    offset = 8
    while offset < len(data):
        length = int.from_bytes(data[offset:offset+4], "big")
        assert data[offset+4:offset+8] in {b"IHDR", b"IDAT", b"IEND"}
        offset += 12 + length
    assert offset == len(data)
    with Image.open(path) as source:
        assert source.format == "PNG" and source.size == (48*cols, 384)
        im = source.convert("RGBA")
    grid = []
    for row in range(8):
        line = []
        for col in range(cols):
            x, y = col * 48, row * 48
            tile = im.crop((x,y,x+48,y+48))
            assert all(lo == hi for lo, hi in tile.getextrema())
            r, g, b, a = tile.getpixel((0,0))
            assert a == 255
            line.append(0.299*r + 0.587*g + 0.114*b)
        grid.append(line)
    # A linear paper-brightness estimate between the top and bottom margins.
    deficits = [[((7-y)*grid[0][x] + y*grid[7][x])/7 - grid[y][x]
                 for x in range(cols)] for y in range(8)]
    profile = [max(column) for column in zip(*deficits)]
    return {
        "sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data),
        "grid": [cols, 8],
        "peak_darkness": [round(v, 2) for v in profile],
        "column_groups": {str(k): groups(profile,k) for k in (4, 6, 8, 10, 12)},
        "groups_allowing_one_column_gap": {
            str(k): groups(profile, k, max_gap=1) for k in (4, 6, 8, 10, 12)
        },
        "cells_at_threshold_8": [
            "".join("#" if value >= 8 else "." for value in row) for row in deficits
        ],
    }


if __name__ == "__main__":
    assert {p.name for p in ASSETS.iterdir()} == {k+".png" for k in WIDTHS}
    print(json.dumps({k: measure(k,w) for k,w in WIDTHS.items()}, indent=2))
