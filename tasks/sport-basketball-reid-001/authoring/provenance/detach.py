import itertools
import json
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.sparse.csgraph import connected_components

assets = Path("sport-basketball-reid-001/environment/assets")
m = json.loads((assets / "proposals.json").read_text())


def pixels(p):
    a = np.asarray(Image.open(assets / p["crop"]).convert("RGB"))
    h, w = a.shape[:2]
    return a, np.round(np.asarray(p["location_xy"]) - [w / 2, h * 11 / 15]).astype(int)


def reliable(i, j):
    a, x = pixels(i)
    b, y = pixels(j)
    off = y - x
    best = None
    for dx in range(-1, 2):
        for dy in range(-1, 2):
            u, v = off + [dx, dy]
            w = min(a.shape[1], u + b.shape[1]) - max(0, u)
            h = min(a.shape[0], v + b.shape[0]) - max(0, v)
            if min(w, h) < 5 or w * h < 100:
                continue
            first = a[max(0, v) : max(0, v) + h, max(0, u) : max(0, u) + w]
            second = b[max(0, -v) : max(0, -v) + h, max(0, -u) : max(0, -u) + w]
            valid = (first != 127).any(axis=-1) & (second != 127).any(axis=-1)
            count = np.all(first == second, axis=-1)[valid].sum()
            if count >= 100 and count >= 0.98 * valid.sum():
                best = int(count)
    return best


for key, row in (m["anchors"] | m["snapshots"]).items():
    items = row["proposals"]
    C = np.zeros((len(items), len(items)))
    for i, j in itertools.combinations(range(len(items)), 2):
        if reliable(items[i], items[j]):
            C[i, j] = 1
    _, groups = connected_components(C, directed=False)
    for i, g in enumerate(groups):
        if g in groups[:i]:
            p = items[i]
            p["location_xy"] = None
(assets / "proposals.json").write_bytes((json.dumps(m, indent=2) + "\n").encode())
