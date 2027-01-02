"""Run python3 authoring/calibrate.py KJ_FOLDER from the task root.

The archived reference, starting poses and contact path stay fixed during refits.
All alternate samples stay in memory or in a temporary directory.
"""

from itertools import pairwise, product
from pathlib import Path
import tempfile

import cv2 as cv
import numpy as np
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation

# This replay selects poses from the submitted depth images before reading
# the registered vertices, then checks all 90 maps and the reference answer.
from check_span import best, expected, marks, pts, rot, solve

PATH = "MNIHLKA"
TARGET = expected("A")[1]


def relative(parent, child):
    """Map coordinates from the child's frame into the parent's frame."""
    u, x = parent
    v, y = child
    return u.T @ v, u.T @ (y - x)


def audit():
    # Substitute fitted joints from M outward. After each substitution
    # the rest of the chain still has its archived relative transforms.
    previous = TARGET
    lengths = []
    print("join  local translation  angle (deg)  shift of A  cumulative error")
    for a, b in pairwise(PATH):
        r, t = relative(best[a], best[b])
        q, u = relative(expected(a), expected(b))
        angle = np.degrees(Rotation.from_matrix(r @ q.T).magnitude())
        arm = rot[b] @ (marks["A"] - marks[b])
        current = best[b][0] @ arm + best[b][1]
        shift = np.linalg.norm(current - previous)
        assert np.isclose(shift, np.linalg.norm((r - q) @ arm + t - u))
        lengths.append(shift)
        error = np.linalg.norm(current - TARGET)
        print(f"{a}{b} {np.linalg.norm(t-u):.5f} {angle:.5f} {shift:.5f} {error:.5f}")
        previous = current
    rounding = np.sqrt(3) * 0.000005
    budget = sum(lengths) + rounding
    print(f"Sum of shift lengths {sum(lengths):.6f}, plus rounding {rounding:.8f}")
    print(f"Next whole scan unit {int(np.ceil(budget))}")
    assert np.allclose(previous, best["A"][1])


def samples(folder, k, phase, subset):
    # Keep the original box centre even for a thinned scan. Shift the
    # sampling grid, then restore that offset on the decoded points.
    idx = subset(len(pts[k])) if callable(subset) else subset
    xyz = (pts[k][idx] - marks[k]) @ rot[k].T - phase
    for axis, name in enumerate("xyz"):
        xy = xyz[:, [(axis + 1) % 3, (axis + 2) % 3]]
        x, y = np.rint(xy * 2 + 239.5).astype(int).T
        z = np.rint(xyz[:, axis] * 200 + 32768).astype(np.uint16)
        for side, op, fill in (("lo", np.minimum, 65535), ("hi", np.maximum, 0)):
            image = np.full((480, 480), fill, np.uint16)
            op.at(image, (y, x), z)
            image[image == 65535] = 0
            name_png = f"{k}_{name}_{side}.png"
            if isinstance(subset, slice) and subset == slice(None) and not phase.any():
                original = cv.imread("environment/assets/" + name_png, cv.IMREAD_UNCHANGED)
                assert np.array_equal(image, original)
            if not cv.imwrite(str(folder / name_png), image):
                raise OSError(name_png)
    model = solve.model(folder, k, 1.25, 0.85)[1].astype(float)
    model[:, :3] += phase
    return model


def refit(folder, signs=(0, 0, 0), subset=slice(None)):
    # Alternate the grid phase between neighbours. Refit each joint from
    # its selected pose using surfaces alone, with the direction prior off.
    points = {
        k: samples(folder, k, (-1)**i * 0.125 * np.array(signs), subset)
        for i, k in enumerate(PATH)
    }
    R, x = np.eye(3), np.zeros(3)
    plain = not any(signs) and subset == slice(None)
    for a, b in pairwise(PATH):
        ref, mov = points[a], points[b]
        if plain:
            # Gaps measured in the archived registration, before any refit.
            U, v = relative(expected(a), expected(b))
            xyz = mov[:, :3] @ U.T + v
            normal = mov[:, 3:] @ U.T
            d, idx = cKDTree(ref[:, :3]).query(xyz)
            nbr = ref[idx]
            keep = (d < 1) & ((normal * nbr[:, 3:]).sum(1) < -0.84)
            gaps = np.abs(((xyz - nbr[:, :3]) * nbr[:, 3:]).sum(1))[keep]
            print(a + b, "matched points", len(gaps), "absolute normal gap p50/p90",
                  np.round(np.percentile(gaps, [50, 90]), 4))
        r, t = relative(best[a], best[b])
        r, t = solve.fine6(ref, mov, cKDTree(ref[:, :3]), r, t, prior=0)
        R, x = R @ r, x + R @ t
    return x


if __name__ == "__main__":
    audit()
    with tempfile.TemporaryDirectory() as d:
        folder = Path(d)
        baseline = refit(folder)
        print("Surface-only refit error", np.linalg.norm(baseline - TARGET))
        for signs in product((-1, 1), repeat=3):
            trial = refit(folder, signs)
            print("Phase", signs, "error", np.linalg.norm(trial - TARGET),
                  "shift", np.linalg.norm(trial - baseline))
        for i in range(10):
            trial = refit(folder, subset=lambda n: np.arange(n) % 10 != i)
            print("Omit residue", i, "error", np.linalg.norm(trial - TARGET),
                  "shift", np.linalg.norm(trial - baseline))
        for i in (0, 1):
            trial = refit(folder, subset=slice(i, None, 2))
            print("Vertex parity", i, "error", np.linalg.norm(trial - TARGET),
                  "shift", np.linalg.norm(trial - baseline))
