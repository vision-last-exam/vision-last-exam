"""Probabilistic evidence on the two hinge circles. Inputs come only from /workspace."""

import json
import os
from pathlib import Path

import cv2
import numpy as np
from scipy.ndimage import gaussian_filter1d

cv2.setNumThreads(1)

DEG = np.arange(-150, 151, dtype=float)
SIDES = ("clear", "black")


def fit_path(scores, penalty=1.0, smooth=1.1):
    """Track the signed angle through frames with weak or missing returns."""
    jump = np.arange(-22, 23)
    grid = np.arange(len(DEG))[:, None] + jump
    cost = np.where(
        (grid >= 0) & (grid < len(DEG)),
        penalty * (0.001 * jump**2 + 0.045 * np.abs(jump)),
        np.inf,
    )
    grid = np.clip(grid, 0, len(DEG) - 1)
    rows = np.arange(len(DEG))
    prev = scores[0]
    links = []
    for row in scores[1:]:
        tests = prev[grid] - cost
        winners = tests.argmax(1)
        links.append(grid[rows, winners])
        prev = row + tests[rows, winners]
    best = [int(prev.argmax())]
    for parent in reversed(links):
        best.append(parent[best[-1]])
    raw = DEG[best[::-1]]
    return gaussian_filter1d(raw, smooth) if smooth else raw


def camera_rays(rig, dx=0, dy=0):
    K = np.asarray(rig["K"])
    x, y = np.meshgrid(np.arange(1, 640, 4), np.arange(1, 368, 4))
    bx, by = rig["registration_offset_px"]
    return np.stack(
        [
            (x - K[0, 2] - bx - dx) / K[0, 0],
            (y - K[1, 2] - by - dy) / K[1, 1],
            np.ones_like(x),
        ],
        2,
    ).reshape(-1, 3)


def basis(rig, k):
    joint = rig["joints"][SIDES[k]]
    axis = np.array(joint["axis"])
    axis = axis / np.linalg.norm(axis)
    # Define zero bearing from the middle-link frame, not the raw image.
    ref = np.array([0.0, 1.0 - 2 * k, 0.0])
    ref -= axis * (ref @ axis)
    ref /= np.linalg.norm(ref)
    return np.asarray(joint["origin_mm"]), np.column_stack(
        (np.cross(axis, ref), ref, axis * (2 * k - 1))
    )


def cap(m):
    return np.clip(m, 0.0, 1.0)


def evidence(points, color, local, k, blur=1.0, clutter=0.13):
    origin, axes = local
    x, y, z = ((points - origin) @ axes).T
    ok = (abs(z) < 85) & (abs(x) < 228) & (abs(y) < 228)
    x, y, z = x[ok], y[ok], z[ok]
    a = np.degrees(np.arctan2(x, y))
    r = np.hypot(x, y)
    b, g, red = color[ok].T
    lum = 0.30 * red + 0.5 * g + 0.2 * b
    yellow = (
        cap((g - b - 28) / 45) * cap((g - 0.48 * red - 9) / 35) * cap((red - 100) / 75)
    )
    gold = (
        cap((g - 0.48 * red - 17) / 14) * cap((g - b - 42) / 30) * cap((red - 137) / 50)
    )
    dark = (
        cap((55 - lum) / 33)
        * cap((48 - b) / 28)
        * cap((64 - red) / 34)
        * cap((35 + red - b) / 20)
    )
    light = cap((lum - 138) / 65) * cap((b - 57) / 80)

    def vote(weights, offset=0, sigma=4):
        indexes = (np.rint(a - offset).astype(int) + 180) % 360
        histogram = np.bincount(indexes, weights=weights, minlength=360)
        angular = gaussian_filter1d(histogram, blur * sigma, mode="wrap")[30:331]
        return np.sqrt(np.maximum(0, 4 * angular))

    # Nominal bearings of painted material differ from those of the mounts.
    paint = 1 if k == 0 else -8
    proximal = (r > 40) & (r < 92 + 10 * k) & (z > -59) & (z < 10)
    near = vote(yellow * proximal, paint)
    rich = vote(gold * proximal, paint)
    raised = (r > 73) & (r < 148) & (z > -2) & (z < 60)
    if k == 0:
        distal = (r > 150) & (r < 211) & (z > -64) & (z < 22)
        tip = 0.33 * vote(yellow * distal, paint, 3) + 0.20 * vote(
            gold * distal, paint, 3
        )
        housing = (
            0.12 * vote(light * raised, 0, 5)
            + 0.086 * vote(raised, 0, 5)
            + 0.22 * vote(dark * raised, 0, 5)
        )
        return 0.32 * near + 0.20 * rich + tip + housing

    mount = (r > 100) & (r < 210) & (z > -39) & (z < 30)
    post = (r > 114) & (r < 214) & (z > 0) & (z < 60)
    black = 0.28 * vote(dark * mount, -3) + 0.20 * vote(
        dark * mount * cap((z + 25) / 18), -3
    )
    # A large high return near the hinge is usually the operator's wrist.
    return (
        0.35 * near
        + 0.28 * rich
        + black
        + 0.15 * vote(dark * post, -3)
        - clutter * vote(raised, -3, 5)
    )


def get_inputs(root, key, take):
    depth = cv2.imread(str(root / (key + "_depth.png")), cv2.IMREAD_UNCHANGED)
    n = len(take["M"])
    assert depth.shape == (n * 92, 160) and depth.dtype == np.uint16
    depth = depth.reshape(n, -1)
    cap_video = cv2.VideoCapture(str(root / (key + ".mp4")))
    imgs = []
    for _ in range(n):
        valid, image = cap_video.read()
        if not valid:
            raise ValueError("Short color file")
        imgs.append(image[1::4, 1::4].reshape(-1, 3))
    cap_video.release()
    return np.asarray(imgs), depth, np.array(take["M"])


def density(rig, inputs, dx=0.0, dy=0.0, blur=1.0, clutter=0.13):
    rays = camera_rays(rig, dx, dy)
    frames, depth, poses = inputs
    locals_ = [basis(rig, k) for k in range(2)]
    results = []
    for im, dm, M in zip(frames, depth, poses):
        good = dm > 0
        pc = (rays[good] * dm[good, None] - M[:, 3]) @ M[:, :3]
        rgb = im[good].astype(float)
        results.append(
            [evidence(pc, rgb, locals_[k], k, blur, clutter) for k in range(2)]
        )
    return np.array(results)


def decode(scores, query_frames, penalty=1.0, smooth=1.1):
    paths = np.column_stack([fit_path(scores[:, k], penalty, smooth) for k in range(2)])
    windows = np.asarray(query_frames)[:, None] + np.arange(-2, 3)
    return paths[windows].mean(axis=1)


def solve(root):
    rig = json.loads((root / "rig.json").read_text())
    takes = json.loads((root / "takes.json").read_text())
    result = {}
    for key, take in sorted(takes.items()):
        scores = density(rig, get_inputs(root, key, take))
        result[key] = decode(scores, take["query_frames"]).round(6).tolist()
    return result


if __name__ == "__main__":
    root = Path(os.getenv("VLE_WORKSPACE_DIR", "/workspace"))
    (root / "answer.json").write_text(
        json.dumps(solve(root), separators=(",", ":")) + "\n"
    )
