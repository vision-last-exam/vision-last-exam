"""Use a separate shale source volume and a geometry-only catalog with no shuffle."""

from pathlib import Path
from itertools import permutations, product
import hashlib
import json
import sys

import numpy as np
from PIL import Image
import tifffile

CUTS = [1, 12, 42, 82, 135]


def canonical(card):
    # Enumerate all even signed permutations of the three local axes.
    forms = []
    for perm in permutations(range(3)):
        parity = (-1) ** sum(perm[i] > perm[j] for i in range(3) for j in range(i + 1, 3))
        for flip in product([0, 1], repeat=3):
            if parity * (-1) ** sum(flip) < 0:
                continue
            order = [2 * ax + (side ^ turn) for ax, turn in zip(perm, flip) for side in (0, 1)]
            forms.append(tuple(int(card[i]) for i in order))
    assert len(forms) == 24
    return min(forms)


def interfaces(source):
    assert (
        hashlib.sha256(source.read_bytes()).hexdigest()
        == "498b7edd9899593edb7a85e10de639814334a87b6e17b29c6805703ffab02c3d"
    )
    a = tifffile.imread(source)
    assert a.shape == (200, 50, 50) and set(np.unique(a)) == {0, 1}
    # Four native sections per depth sample. Each 5x5 side receives up to
    # 100 pore hits from its outer strip. Pair the two opposing strips.
    field = a.reshape(50, 4, 50, 50).sum(1).astype(int)
    counts = np.empty((3, 9, 10, 10, 2), int)
    faces = np.zeros((10, 10, 10, 6), int)
    for axis in range(3):
        f = np.moveaxis(field, 2 - axis, 0)
        loc = np.moveaxis(faces, 2 - axis, 0)
        left, right = [
            f[start : start + 45 : 5].reshape(9, 10, 5, 10, 5).sum((2, 4)) for start in (4, 5)
        ]
        counts[axis] = np.stack([left, right], axis=-1)
        size = np.searchsorted(CUTS, left + right, side="right") + 1
        sign = np.where(left >= right, 1, -1)
        loc[:-1, :, :, 2 * axis] = size * sign
        loc[1:, :, :, 2 * axis + 1] = -size * sign
    return counts, faces.reshape(-1, 6)


def build(source, root):
    assets = root / "environment/assets"
    for folder in (assets, root / "tests", root / "solution"):
        folder.mkdir(parents=True, exist_ok=True)
    samples, faces = interfaces(source)
    catalog = sorted(map(canonical, faces))
    y, x = np.indices((40, 40)) - 20
    d = x * x + y * y
    for k in range(10):
        grid = np.empty((800, 1200, 3), np.uint8)
        for j, card in enumerate(catalog[100 * k : 100 * (k + 1)]):
            for f, s in enumerate(card):
                u = (j % 10) * 120 + (f % 3) * 40
                v = (j // 10) * 80 + (f // 3) * 40
                cell = grid[v : v + 40, u : u + 40]
                cell[:] = [241, 245, 249]
                cell[:1] = cell[:, :1] = [177, 197, 203]
                r = 4 + 2 * abs(s)
                if s > 0:
                    cell[d <= r * r] = [222, 89, 24]
                if s < 0:
                    cell[(d <= r * r) & (d > (r - 3) ** 2)] = [16, 75, 164]
        Image.fromarray(grid).save(assets / f"{k:02}.png")
    (root / "tests/gt.json").write_text(json.dumps(catalog) + "\n")
    (root / "solution/sides.json").write_text(
        json.dumps({"cuts": CUTS, "samples": samples.tolist()}) + "\n"
    )
    print(len(catalog), len(set(catalog)), np.bincount(np.abs(faces).ravel()).tolist())


if __name__ == "__main__":
    build(Path(sys.argv[1]), Path(sys.argv[2]))
