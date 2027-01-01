"""Deterministic geometry-only controls with 115 public seeds inferred per trial."""
from pathlib import Path
import sys

import numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "solution"))
sys.path.insert(0, str(ROOT / "authoring"))
from controls import report
from restore import occupied


def regions(xyz):
    # Give each of the largest connected regions one label. Fill all remaining
    # points from the nearest labelled point in 3D.
    mask = np.zeros((381, 512, 800), dtype=bool)
    index = tuple(xyz[:, ::-1].T)
    mask[index] = True
    for connectivity in [1, 2, 3]:
        structure = ndimage.generate_binary_structure(3, connectivity)
        grid, count = ndimage.label(mask, structure=structure)
        ids = grid[index]
        del grid
        sizes = np.bincount(ids)
        assert count >= 115 and sizes[0] == 0
        keep = np.argsort(-sizes, kind="stable")[:115]
        lut = np.zeros(count + 1, dtype="u1")
        lut[keep] = np.arange(1, 116)
        labels = lut[ids]
        use = labels > 0
        print(f"{count} regions, largest {sizes.max()/len(ids):.3%}", flush=True)
        near = cKDTree(xyz[use]).query(xyz[~use])[1]
        labels[~use] = labels[use][near]
        report(f"connected-{structure.sum() - 1}", labels)


def stems(xyz):
    # Detect upright lower stems by persistence in a height band, then partition
    # by horizontal distance. Suppress local peaks greedily by physical distance.
    for low, high in [(5, 25), (10, 50), (5, 95)]:
        band = xyz[(xyz[:, 2] >= low) & (xyz[:, 2] < high)]
        grid = np.zeros((512, 800), dtype=float)
        np.add.at(grid, (band[:, 1], band[:, 0]), 1)
        density = ndimage.gaussian_filter(grid, 2)
        density[grid == 0] = 0
        for radius in [10, 20, 30]:
            field = density.copy()
            centers = []
            y, x = np.ogrid[:512, :800]
            spacing = radius
            while len(centers) < 115:
                row, col = np.unravel_index(field.argmax(), field.shape)
                if field[row, col] <= 0:
                    # Crowded sites may require admitting closer peaks.
                    spacing //= 2
                    assert spacing > 0
                    field = density.copy()
                    for old_x, old_y in centers:
                        field[(x-old_x)**2 + (y-old_y)**2 < spacing**2] = 0
                    continue
                centers.append((col, row))
                field[(x-col)**2 + (y-row)**2 < spacing**2] = 0
            labels = cKDTree(centers).query(xyz[:, :2])[1] + 1
            report(f"stems-{low}-{high}-r{radius}-last{spacing}", labels)


if __name__ == "__main__":
    points = np.concatenate(list(occupied(ROOT / "environment/assets"))).astype("i4")
    regions(points)
    stems(points)
