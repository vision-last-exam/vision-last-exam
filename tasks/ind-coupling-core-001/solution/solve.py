"""Reconstruct one physical interface network; match each site to a scanned card."""

from collections import defaultdict
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image

VECTORS = [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]


def orientation_table():
    rotations = []
    for u, a in enumerate(VECTORS):
        for v, b in enumerate(VECTORS):
            if np.dot(a, b) != 0:
                continue
            c = VECTORS.index(tuple(np.cross(a, b)))
            # Assign each local face to its rotated world direction.
            rotations.append((u, v, np.argsort([u, u ^ 1, v, v ^ 1, c, c ^ 1])))
    return rotations


def catalog(assets):
    cards = []
    for k in range(10):
        plate = np.asarray(Image.open(assets / f"{k:02}.png"))
        for j in range(100):
            row = []
            for f in range(6):
                y = 80 * (j // 10) + 40 * (f // 3) + 20
                x = 120 * (j % 10) + 40 * (f % 3) + 20
                scan = plate[y, x : x + 20]
                indices = np.flatnonzero(scan[:, 0] < 100)
                if len(indices):
                    row.append(-((int(indices[-1]) - 4) // 2))
                else:
                    pins = np.flatnonzero(scan[:, 2] == 24)
                    row.append((int(pins[-1]) - 4) // 2 if len(pins) else 0)
            cards.append(np.array(row))
    return cards


def solve(assets):
    raw = json.loads(Path(__file__).with_name("sides.json").read_text())
    network = np.zeros((10, 10, 10, 6), int)
    for axis, rows in enumerate(raw["samples"]):
        for idx in np.ndindex(9, 10, 10):
            edge = list(idx)
            i = edge.pop(0)
            edge.insert(2 - axis, i)
            a, b = rows[idx[0]][idx[1]][idx[2]]
            size = 1 + sum(a + b >= threshold for threshold in raw["cuts"])
            plug = size if a >= b else -size
            network[tuple(edge) + (2 * axis,)] = plug
            edge[2 - axis] += 1
            network[tuple(edge) + (2 * axis + 1,)] = -plug
    options = defaultdict(list)
    turns = orientation_table()
    for index, card in enumerate(catalog(assets)):
        for u, v, perm in turns:
            options[tuple(card[perm])].append([index, u, v])
    assigned = set()
    assembly = []
    for face in network.reshape(-1, 6):
        pick = next(p for p in options[tuple(face)] if p[0] not in assigned)
        assigned.add(pick[0])
        assembly.append(pick)
    return {"core": assembly}


if __name__ == "__main__":
    root = Path(sys.argv[1])
    (root / "answer.json").write_text(json.dumps(solve(root / "assets")) + "\n")
