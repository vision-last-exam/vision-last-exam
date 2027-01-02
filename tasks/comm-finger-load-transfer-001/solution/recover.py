"""Verify a visual reconstruction from the two reels and anonymous contact log."""

import json
import sys
from itertools import combinations
from pathlib import Path

import cv2
import numpy as np
from scipy.optimize import linear_sum_assignment

DIGITS = "TIMRL"
# Visual observations in panel-local pixels, read off each reel at frame 15
# of each block. A three-point row marks thumb, index and middle. A four-point
# row marks index, middle, ring and little. The two lists are in reel order.
A = [
    [[280, 192], [197, 278], [210, 332], [262, 432]],
    [[454, 591], [290, 553], [225, 469]],
    [[250, 328], [202, 438], [240, 514], [337, 587]],
    [[287, 371], [234, 461], [252, 519], [327, 602]],
    [[519, 532], [299, 467], [245, 360]],
    [[295, 203], [260, 298], [290, 354], [382, 425]],
    [[480, 555], [257, 478], [205, 373]],
    [[511, 411], [288, 333], [238, 236]],
    [[466, 401], [252, 341], [199, 252]],
    [[240, 361], [200, 460], [226, 524], [316, 599]],
]
B = [
    [[455, 207], [515, 296], [482, 379], [376, 466]],
    [[274, 383], [479, 305], [506, 219]],
    [[466, 327], [525, 418], [494, 500], [389, 583]],
    [[247, 336], [428, 295], [476, 219]],
    [[427, 334], [486, 436], [440, 534], [332, 601]],
    [[430, 143], [490, 210], [478, 271], [418, 365]],
    [[246, 414], [468, 339], [510, 240]],
    [[212, 539], [418, 467], [460, 370]],
    [[235, 505], [440, 485], [520, 388]],
    [[418, 219], [472, 309], [443, 387], [328, 471]],
]


def homography(camera):
    # Transform pad coordinates into the source camera and subtract the crop.
    sensor = np.array([[0, -135 / 105, 149], [0, 0, -1], [235 / 185, 0, 16],
                       [0, 0, 1]])
    x, y = camera["crop_origin_px"]
    d = camera["intrinsics_px"]
    intrinsic = np.array([[d["fx"], 0, d["cx"] - x],
                          [0, d["fy"], d["cy"] - y], [0, 0, 1]])
    return intrinsic @ np.array(camera["world_to_camera_mm"])[:3] @ sensor


def blocks(path):
    source = cv2.VideoCapture(str(path))
    try:
        for _ in range(10):
            samples = []
            for local in range(30):
                ok, frame = source.read()
                if not ok:
                    raise ValueError("incomplete recording")
                if 12 <= local <= 18:
                    samples.append(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY))
            yield [im[:, :660] for im in samples], [im[:, 660:] for im in samples]
    finally:
        source.release()


def stabilize(points, images):
    # Average out small hand motion without crossing a cut or tracking
    # through contact onset or release.
    origin = np.asarray(points, dtype=np.float32)
    observations = [origin]
    for i, im in enumerate(images):
        if i != 3:
            q, valid, _ = cv2.calcOpticalFlowPyrLK(
                images[3], im, origin, None, winSize=(25, 25), maxLevel=1)
            observations.append(np.where(valid.astype(bool), q, origin))
    return np.median(observations, axis=0)


def pad_points(marks, camera):
    inverse = np.linalg.inv(homography(camera))
    out = np.full((len(marks), 5, 2), np.nan)
    for i, group in enumerate(marks):
        xy1 = np.column_stack([group, np.ones(len(group))])
        projected = xy1 @ inverse.T
        first = 0 if len(group) == 3 else 1
        out[i, first:first+len(group)] = projected[:, :2] / projected[:, 2:]
    return out


def observations(root, pad):
    marks_a, marks_b = [], []
    for i, (panel_a, panel_b) in enumerate(blocks(root / "touch.mp4")):
        marks_a.append(stabilize(A[i], panel_a))
        marks_b.append(stabilize(B[i], panel_b))
    return pad_points(marks_a, pad["cameras"][0]), pad_points(marks_b, pad["cameras"][1])


def pair_views(a, b):
    # Index and middle provide a hand-specific baseline in both views.
    # Opposed cameras must see complementary sides of the same hand.
    delta = a[:, None, 1:3] - b[None, :, 1:3]
    cost = np.sum(delta**2, axis=(2, 3))
    same_side = np.isnan(a[:, None, 0, 0]) == np.isnan(b[None, :, 0, 0])
    cost[same_side] = np.inf
    _, pairing = linear_sum_assignment(cost)
    points = np.nanmean(np.stack([a, b[pairing]]), axis=0)
    return pairing, points, cost


def normalize(signal):
    centred = signal - signal.mean(axis=-1, keepdims=True)
    return centred / np.maximum(np.linalg.norm(centred, axis=-1, keepdims=True), 1e-9)


def patches(path, radius):
    """Sample the same local skin/pad neighbourhood throughout each approach and release."""
    length = 2 * radius + 1
    out = np.zeros((2, 10, 5, 30, length, length, 3), dtype=np.uint8)
    source = cv2.VideoCapture(str(path))
    try:
        for block in range(10):
            for t in range(30):
                ok, frame = source.read()
                if not ok:
                    raise ValueError("incomplete recording")
                for view, marks in enumerate((A[block], B[block])):
                    for digit, (x, y) in enumerate(marks, 0 if len(marks) == 3 else 1):
                        x += 660 * view
                        out[view, block, digit, t] = frame[
                            y-radius:y+radius+1, x-radius:x+radius+1]
    finally:
        source.release()
    return out


def appearance(crops, pairing):
    # Ordinary skin colour varies across fingers. Compare each patch to that
    # same finger in its settled pose, then combine available views.
    samples = crops.astype(np.float32)
    settled = np.median(samples[:, :, :, 12:19], axis=3, keepdims=True)
    difference = np.abs(samples - settled).mean(axis=(-3, -2, -1))
    traces = -normalize(difference)
    return traces[0] + traces[1, pairing]


def visual_hands():
    return np.array(["left" if len(row) == 4 else "right" for row in A])


def align(points, visual, contacts, weight=90, geometry=True, refine=True, continuous=False):
    """Match 50 contacts jointly, with an optional leave-one-press-out edge correction."""
    columns = np.array([c[1] for c in contacts])
    force = np.array([c[3] for c in contacts])
    # Contact is more observable than absolute force. The proxy is used only
    # for matching. The 2% gate for scoring uses all raw regions below.
    proxy = force if continuous else (force > 0.05 * force.max(1, keepdims=True)).astype(float)
    similarity = normalize(visual.reshape(50, 30)) @ normalize(proxy).T
    hands = visual_hands()
    allowed = np.repeat(hands, 5)[:, None] == np.array([c[0] for c in contacts])[None]

    def assign(u):
        # A 3-cell location error and 0.10 correlation loss cost the same.
        distance = (u.reshape(50, 1) - columns[None]) ** 2 if geometry else 0
        cost = np.where(allowed, distance + weight * (1 - similarity), np.inf)
        return linear_sum_assignment(cost)[1], cost

    u = points[:, :, 0]
    matched, costs = assign(u)
    if geometry and refine:
        # The visible lower edge is displaced from the centre of pressure.
        # Estimate the signed offset per digit from the other four presses
        # in the same view configuration. No reference IDs are used.
        offset = columns[matched].reshape(10, 5) - u
        correction = np.stack([
            np.median(offset[(hands == hand) & (np.arange(10) != i)], axis=0)
            for i, hand in enumerate(hands)
        ])
        matched, costs = assign(u + correction)
    return matched, costs


def loads(contacts, assignment, filtered_gate=False):
    region = np.array([c[2] for c in contacts])[assignment].reshape(10, 5, 30)
    fingertip = np.array([c[3] for c in contacts])[assignment].reshape(10, 5, 30)
    whole = (fingertip if filtered_gate else region).sum(axis=1)
    hands = visual_hands()
    results, intervals = [], []
    for i, hand in enumerate(hands):
        threshold = 0.02 * whole[hands == hand].max()
        active = np.flatnonzero(whole[i] > threshold)
        first, stop = active[0], active[-1] + 1
        intervals.append([first, stop])
        early = fingertip[i, :, first:first+5].sum(1)
        late = fingertip[i, :, stop-5:stop].sum(1)
        results.append(np.column_stack([early, late]))
    return np.array(results), np.array(intervals)


def reverse_load(loads):
    early, late = np.moveaxis(loads, 2, 0)
    delta = late / late.sum(1, keepdims=True) - early / early.sum(1, keepdims=True)
    ranked = []
    for a, b in combinations(range(len(delta)), 2):
        # Opposite signs are necessary. A digit can donate in only one direction.
        common = np.minimum(abs(delta[a]), abs(delta[b])) * (delta[a] * delta[b] < 0)
        donor_a = DIGITS[np.argmax(common * (delta[a] < 0))]
        donor_b = DIGITS[np.argmax(common * (delta[b] < 0))]
        ranked.append((float(common.sum()), [[a + 1, donor_a], [b + 1, donor_b]]))
    return sorted(ranked, reverse=True)


def solve(root):
    pad = json.loads((root / "pad.json").read_text())
    pairing, points, _ = pair_views(*observations(root, pad))
    visual = appearance(patches(root / "touch.mp4", 12), pairing)
    assignment, _ = align(points, visual, pad["contacts"])
    impulses, _ = loads(pad["contacts"], assignment)
    ranked = reverse_load(impulses)
    (root / "answer.json").write_text(json.dumps({"reversal": ranked[0][1]}) + "\n")


if __name__ == "__main__":
    solve(Path(sys.argv[1]))
