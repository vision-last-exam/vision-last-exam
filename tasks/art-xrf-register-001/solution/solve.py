"""Read the plate directly. Search only strict order constraints."""
import json
from itertools import permutations, product
from math import prod
from pathlib import Path
import sys

import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt
from scipy.optimize import linear_sum_assignment

ELEMENTS = ("Fe", "Cu", "Pb")
OPS = [f"{letter}{k}" for letter in "NH" for k in range(4)]


def align(m, op):
    base = np.fliplr(m) if op[0] == "H" else m
    return np.rot90(base, -int(op[1]))


def read(path):
    """Digitize the nine markers after each zero point in every panel."""
    im = np.array(Image.open(path).convert("RGB"), dtype=int)
    maps = np.stack(
        [im[104:512:24, left + 12 : left + 408 : 24, 0] for left in (68, 544, 1020)]
    )
    orange = im[:, :, 0] - im[:, :, 1] > 75
    line = (im[:, :, 0] < 70) & (im[:, :, 2] > im[:, :, 0] + 30)
    distance = distance_transform_edt(~(line | orange))
    heights = np.empty((4, 3, 4, 9), dtype=int)
    for row, col in product(range(4), range(3)):
        x0 = 80 + 476 * col
        y0 = 902 + 330 * row
        columns = []
        for x in range(x0, x0 + 361, 40):
            markers = np.flatnonzero(orange[y0 - 307 : y0 + 9, x]) + y0 - 307
            columns.append(markers.reshape(4, 3)[:, 1])
        # Markers are in top-down order in each column. Site 1 starts
        # at the bottom. At a crossing the next marker can change rank.
        current = np.arange(3, -1, -1)
        zero = columns[0][current]
        for i, (a, b) in enumerate(zip(columns, columns[1:])):
            dx = np.arange(2, 39)
            y = a[:, None, None] + (b[None, :, None] - a[:, None, None]) * dx / 40
            cost = distance[np.rint(y).astype(int), x0 + i * 40 + dx].sum(axis=-1)
            _, match = linear_sum_assignment(cost)
            current = match[current]
            heights[row, col, :, i] = zero - b[current]
    return maps, heights


def net(bars):
    left, middle, right = bars.reshape(4, 3, 4, 3, 3).sum(-1).transpose(3, 0, 1, 2)
    return 2 * middle - left - right


def segments():
    return np.array(
        [
            [(x + i * dx, y + i * dy) for i in range(4)]
            for x, y in product(range(17), repeat=2)
            for dx, dy in product((-1, 0, 1), repeat=2)
            if (dx or dy) and 0 <= x + 3 * dx < 17 and 0 <= y + 3 * dy < 17
        ]
    )


def search(maps, values):
    order = values.argsort(axis=-1)
    paths = segments()
    for b, c in product(OPS, repeat=2):
        aligned = np.stack([maps[0], align(maps[1], b), align(maps[2], c)])
        at_sites = aligned[:, paths[:, :, 1], paths[:, :, 0]]
        for symbols in permutations(ELEMENTS):
            # Four scans, three element channels, all candidate lines, four sites.
            pixels = at_sites[[symbols.index(e) for e in ELEMENTS]]
            ranked = np.take_along_axis(pixels[None], order[:, :, None, :], axis=-1)
            matches = (np.diff(ranked, axis=-1) > 0).all(axis=(1, 3))
            yield symbols, b, c, matches


def solve(path):
    maps, bars = read(path)
    solution = None
    total = 0
    for symbols, b, c, matches in search(maps, net(bars)):
        count = prod(map(int, matches.sum(axis=1)))
        total += count
        if count == 1:
            picked = segments()[matches.argmax(axis=1)]
            solution = dict(
                elements=dict(zip("ABC", symbols)),
                align=dict(B=b, C=c),
                tracks={
                    f"T{i}": line[[0, 3]].ravel().tolist()
                    for i, line in enumerate(picked, 1)
                },
            )
    if total != 1:
        raise ValueError(f"Expected one complete registration, got {total}")
    return solution


if __name__ == "__main__":
    work = Path(sys.argv[1])
    (work / "answer.json").write_text(
        json.dumps(solve(work / "plate.png"), indent=2) + "\n"
    )
