"""Check source geometry, camera-space diagrams and original PNGs."""
import json
from pathlib import Path

import numpy as np
from PIL import Image

import geometry as g

ROOT = Path(__file__).resolve().parents[1]


def project(curve):
    eye = np.array([0., 9.6, 1.65])
    forward = np.array([0., .12, 0.]) - eye
    forward /= np.linalg.norm(forward)
    right = np.array([1., 0., 0.])
    down = np.cross(forward, right)
    depth = (curve - eye) @ forward
    xy = (curve - eye) @ np.stack([right, down], axis=1)
    pixels = 700 + 700 / np.tan(np.deg2rad(22)) * xy / depth[:, None]
    return pixels, 1 / depth


def audit():
    g._self_test_kauffman()
    truth = json.loads((ROOT / "tests/gt.json").read_text())
    rng = np.random.default_rng(16305)
    n = int(rng.choice([3, 4, 5]))
    flags = [True] * n + [False] * (8 - n)
    rng.shuffle(flags)
    for i, flag in enumerate(flags, 1):
        curve, count, poly = g._synthesize_single_rope(flag, 16305 + i * 313)
        table_pd, table = g.diagram(curve[:, [0, 2]].astype(float), curve[:, 1])
        pixels, inv_depth = project(curve)
        camera_pd, camera = g.diagram(pixels, inv_depth)
        path = ROOT / f"environment/assets/ropes/rope_{i}.png"
        image = np.asarray(Image.open(path)).astype(int)
        x, y = np.floor(pixels).astype(int).T
        hits = np.count_nonzero(image[y, x, 2] > image[y, x, 0])
        assert image.shape[:2] == (1400, 1400) and hits == len(curve)
        assert len(table_pd) == count and table == camera
        label = "unknot" if camera == {0: 1} else "knotted"
        assert truth[str(i)] == label
        print(i, label, "crossings", count, len(camera_pd), "vertices", hits,
              "terms before and after lifting", len(poly), len(camera))
        # Signed, one-based overpass visits in underpass order for solve.sh.
        visits = []
        size = 2 * len(camera_pd)
        for _, b, _, d in sorted(camera_pd):
            visits.append(-(b + 1) if (b + 1) % size == d else d + 1)
        print("visits", visits, flush=True)


if __name__ == "__main__":
    audit()
