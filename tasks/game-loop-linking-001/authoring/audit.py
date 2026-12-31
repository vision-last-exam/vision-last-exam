"""Compare the 3D integral with signed crossings in the rendered projection."""
import json
from pathlib import Path

import numpy as np

from geometry import _find_curve_crossings, geometry


def project(curves):
    # Same pinhole camera as render.py. Pixel y increases downward.
    eye = np.array([0, 11.4, 2.7])
    forward = np.array([0, 0.10, 0.05]) - eye
    forward /= np.linalg.norm(forward)
    right = np.array([1, 0, 0])
    down = np.cross(forward, right)
    points = np.asarray(curves) - eye
    depth = points @ forward
    focal = 825 / np.tan(np.deg2rad(47 / 2))
    xy = points @ np.stack([right, down], axis=1)
    return [1100, 825] + focal * xy / depth[..., None], depth


def sample(xy, depth, loop, index):
    k = int(index)
    next_k = (k + 1) % len(xy[loop])
    t = index - k
    # Inverse depth varies linearly along a projected straight segment.
    inv_z = (1 - t) / depth[loop, k] + t / depth[loop, next_k]
    return inv_z, xy[loop, next_k] - xy[loop, k]


def main():
    curves, _, _, integral = geometry()
    truth = json.loads((Path(__file__).parents[1] / "tests/gt.json").read_text())
    assert integral == truth
    xy, depth = project(curves)
    crossings = _find_curve_crossings(xy, closed=True)
    signs = {key: [] for key in truth}
    for i, u, j, v, point, _ in crossings:
        zi, ti = sample(xy, depth, i, u)
        zj, tj = sample(xy, depth, j, v)
        key = "ABCDE"[i] + "ABCDE"[j]
        sign = np.sign((zi - zj) * np.linalg.det([ti, tj]))
        assert sign != 0
        signs[key].append(int(sign))
        print(key, *point.round(1), "over", key[0 if zi > zj else 1], int(sign))

    assert len(crossings) == 32
    for key, sequence in signs.items():
        assert abs(sum(sequence)) == 2 * truth[key], key
    print("All ten pairs agree with the 3D integral and stored ground truth.")


if __name__ == "__main__":
    main()
