"""Measure two changes in the projected flight velocity. Reads only the supplied PNGs."""
import json
import os
from pathlib import Path

import cv2 as cv
import numpy as np

cv.setNumThreads(1)


def photos(root):
    return np.array([cv.imread(str(root / f"view{i:02}.png"), cv.IMREAD_GRAYSCALE)
                     for i in range(17)], dtype=np.float32) / 255


def project(H, points):
    h = np.c_[points, np.ones(len(points))] @ H.T
    return h[:, :2] / h[:, 2:]


def texture(im):
    return np.uint8(np.clip((im * 16 - 5) * 23, 0, 255))


def register(images, ratio=.8, cutoff=3.5):
    sift = cv.SIFT_create(contrastThreshold=.015)
    poses = [np.eye(3)]
    for j, im in enumerate(images):
        keys, features = sift.detectAndCompute(texture(im), None)
        points = np.float32([k.pt for k in keys])
        if j:
            matches = cv.BFMatcher().knnMatch(features, desc, k=2)
            i, l = np.array([(a.queryIdx, a.trainIdx) for a, b in matches
                             if a.distance < ratio * b.distance]).T
            matrix, inliers = cv.findHomography(points[i], before[l], cv.RANSAC, cutoff)
            if inliers.sum() < 20:
                raise ValueError("too few rock matches")
            poses.append(poses[-1] @ matrix)
        before, desc = points, features
    return np.stack(poses)


def changes(images, poses, window=31, neighbors=2):
    """Cancel registered rocks and their local relief. Keep both signs of change."""
    maps = []
    y, x = np.indices(images[0].shape, dtype=np.float32)
    for j, im in enumerate(images):
        stack = []
        for k in range(max(0, j - neighbors), min(len(images), j + neighbors + 1)):
            if k == j:
                continue
            H = np.linalg.inv(poses[j]) @ poses[k]
            back = cv.warpPerspective(images[k], H, im.shape[::-1], borderMode=cv.BORDER_REFLECT)
            flow = cv.calcOpticalFlowFarneback(texture(im), texture(back), None,
                                               .5, 3, window, 3, 7, 1.5, 0)
            back = cv.remap(back, x + flow[:, :, 0], y + flow[:, :, 1], cv.INTER_LINEAR,
                            borderMode=cv.BORDER_REFLECT)
            d = im - back
            d -= cv.GaussianBlur(d, (0, 0), 4)
            stack.append(cv.GaussianBlur(d, (0, 0), .63))
        maps.append(np.median(stack, axis=0))
    return np.stack(maps)


def peaks(im, n=60):
    # Score the point relative to the local texture residual. Ignore the warp boundary.
    z = abs(im) / (cv.GaussianBlur(abs(im), (0, 0), 6) + .12 / 16)
    y, x = np.where((cv.dilate(z, np.ones((5, 5), np.uint8)) == z) & (z > 0))
    p = np.c_[x, y]
    order = np.argsort(-z[y, x])
    inside = (p.min(1) >= 20) & ((im.shape[::-1] - p).min(1) >= 20)
    k = order[inside[order]][:n]
    return p[k], z[y[k], x[k]]


def track(residual, poses, dark=.25, frame=8, bend=2, width=2):
    """Second-order dynamic program in terrain coordinates.

    An opaque shadow can only darken a rock. Keep dim candidates for the tumbling
    lander, but give direct positive reflections more weight. A heavy-tailed
    acceleration cost admits genuine velocity changes.
    """
    pairs = [peaks(d) for d in residual]
    loc = np.stack([p for p, v in pairs])
    score = np.stack([v for p, v in pairs])
    values = residual[np.arange(len(loc))[:, None], loc[:, :, 1], loc[:, :, 0]]
    score *= np.where(values < 0, dark, 1)
    pos = np.stack([project(np.linalg.inv(poses[frame]) @ H, p) for H, p in zip(poses, loc)])
    vel = pos[1:, None] - pos[:-1, :, None]
    cost = -score[0, :, None] - score[1, None, :]
    pointers = []
    for j in range(2, len(loc)):
        dv = vel[j-1, None] - vel[j-2, :, :, None]
        loss = bend * np.log1p(np.sum(dv * dv, axis=-1) / width**2)
        choices = cost[:, :, None] + loss
        cost = choices.min(axis=0) - score[j, None, :]
        pointers.append(choices.argmin(0))
    path = list(np.unravel_index(cost.argmin(), cost.shape))
    for ptr in pointers[::-1]:
        path.insert(0, ptr[path[0], path[1]])
    take = np.arange(len(loc)), path
    return pos[take], loc[take], np.asarray(path)


def knots(step=.05, curve=True):
    # At least two sampling intervals to identify each arc's projected velocity.
    t, u = np.meshgrid(np.arange(2, 14 + .001, step), np.arange(2, 14 + .001, step))
    valid = u - t >= 2 - 1e-8
    t, u = t[valid], u[valid]
    times = np.column_stack((t, u)) * 32
    x = np.arange(17)
    d = x - t[:, None]
    columns = [np.ones_like(d), d, np.maximum(d, 0), np.maximum(x - u[:, None], 0)]
    # Range changes rapidly on descent. Two short skips stay close to the terrain.
    if curve:
        columns.append(np.minimum(d, 0)**2)
    basis = np.stack(columns, axis=-1)
    return times, np.linalg.qr(basis, mode="reduced")[0]


def profile(positions, models):
    times, q = models
    explained = np.swapaxes(q, 1, 2) @ positions
    err = np.maximum(0, (positions**2).sum() - (explained**2).sum(axis=(1, 2)))
    rms = np.sqrt(err / positions.size)
    return times[rms.argmin()], rms


def main():
    root = Path(os.environ.get("VLE_WORKSPACE_DIR", "/workspace"))
    a = photos(root)
    h = register(a)
    y, _, _ = track(changes(a, h), h)
    times, _ = profile(y, knots())
    answer = {"seconds": times.round(3).tolist()}
    (root / "answer.json").write_text(json.dumps(answer) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
