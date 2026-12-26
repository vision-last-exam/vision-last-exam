"""Produce four predictions using only a directory of public inputs and no learned models."""

import argparse
import json
from pathlib import Path

import cv2 as cv
import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra
from scipy.spatial.distance import cdist


def path_distances(response, points):
    # Least-cost distance on an 8-connected grid with a finite background penalty.
    scale = np.percentile(response, 99.7)
    cost = 1 / (0.04 + np.clip(response / max(scale, 1e-6), 0, 1))
    src = []
    dst = []
    weight = []
    h, w = cost.shape
    grid = np.arange(h * w).reshape(h, w)
    for dy, dx in [(0, 1), (1, -1), (1, 0), (1, 1)]:
        yy = slice(0, h - dy)
        xx = slice(max(0, -dx), w - max(0, dx))
        a = grid[yy, xx].ravel()
        b = a + dy * w + dx
        src.append(a)
        dst.append(b)
        weight.append((cost.ravel()[a] + cost.ravel()[b]) * np.hypot(dy, dx) * 0.5)
    graph = csr_matrix(
        (np.concatenate(weight), (np.concatenate(src), np.concatenate(dst))),
        shape=(w * h, w * h),
    )
    ids = points[:, 1] * w + points[:, 0]
    return dijkstra(graph, directed=False, indices=ids)[:, ids]


def skeleton_response(im):
    # Morphological skeleton of dark tubes, softened to bridge gaps and off-axis queries.
    kernel = cv.getStructuringElement(cv.MORPH_ELLIPSE, (29, 29))
    bh = smooth(cv.morphologyEx(im, cv.MORPH_BLACKHAT, kernel), 1.6)
    binary = cv.threshold(bh, 0, 1, cv.THRESH_BINARY + cv.THRESH_OTSU)[1]
    cross = cv.getStructuringElement(cv.MORPH_CROSS, (3, 3))
    partial = binary.copy()
    skeleton = np.zeros_like(binary)
    while np.any(partial):
        opened = cv.morphologyEx(
            partial, cv.MORPH_OPEN, cross, borderType=cv.BORDER_CONSTANT, borderValue=0
        )
        skeleton |= partial - opened
        partial = cv.erode(partial, cross, borderType=cv.BORDER_CONSTANT, borderValue=0)
    return smooth(skeleton.astype(np.float32), 1.25) + 0.08 * binary


def anatomy(points, distances):
    # Approximate the ostium by a superior point. A tree bending left and back
    # toward the right suggests RCA. Infer the trunk from distances to the root.
    x, y = points.T
    left = int(x.argmin())
    high = int(y.argmin())
    labels = [""] * len(points)
    if x[high] - x[left] > 0.25 * np.ptp(x) and y[left] > y[high] + 0.4 * np.ptp(y):
        root = high
        others = sorted(
            (i for i in range(len(points)) if i != root),
            key=distances[root].__getitem__,
        )
        mid, distal = others[:2]
        pda, pl = sorted(others[2:], key=lambda i: -y[i])
        labels[root], labels[mid], labels[distal], labels[pda], labels[pl] = (
            "1",
            "2",
            "3",
            "4",
            "16",
        )
    else:
        root = left
        labels[root] = "5"
        others = sorted(
            (i for i in range(len(points)) if i != root),
            key=distances[root].__getitem__,
        )
        # A nearly vertical long trunk favors the LAD. The first diagonal
        # diverges from the root-to-apex geodesic before its terminal third.
        apex = int(y.argmax())
        if np.ptp(y) > np.ptp(x) and apex != root:
            along = [i for i in others if i != apex]
            side = max(along, key=lambda i: distances[root, i] + distances[i, apex])
            proximal, middle = [i for i in along if i != side]
            labels[proximal], labels[middle], labels[apex], labels[side] = (
                "6",
                "7",
                "8",
                "9",
            )
        else:
            lad, cx = sorted(others[:2], key=lambda i: y[i])
            trunk, branch = sorted(others[2:], key=lambda i: x[i])
            labels[lad], labels[cx], labels[trunk] = "6", "11", "13"
            # An upper branch connected to the LAD suggests a diagonal.
            if distances[branch, lad] < distances[branch, cx]:
                labels[branch] = "9"
            elif distances[branch, cx] < distances[branch, trunk]:
                labels[branch] = "12a"
            else:
                labels[branch] = "14"
    return labels


def smooth(a, sigma):
    return cv.GaussianBlur(a, (0, 0), sigma)


def vesselness(im):
    # Positive dominant normal curvature for a dark tube.
    tubeness = []
    for sigma in (1.8, 3.0, 5.0, 7.0):
        g = smooth(im.astype(np.float32), sigma)
        xx, xy, yy = [
            cv.Sobel(g, cv.CV_32F, i, 2 - i) * (0.25 * sigma * sigma) for i in (2, 1, 0)
        ]
        gap = np.hypot(xx - yy, 2 * xy)
        large = (xx + yy + gap) * 0.5
        small = (xx + yy - gap) * 0.5
        shape = np.exp(-2 * small**2 / (large**2 + 1e-5))
        strength = 1 - np.exp(-(large**2 + small**2) / (2 * 18**2))
        tubeness.append((large > 0) * shape * strength)
    return np.maximum.reduce(tubeness)


def gap_score(response):
    # Search for a local signal dip between two high-response shoulders.
    best = np.zeros_like(response)
    for theta in np.arange(0, np.pi, np.pi / 12):
        for length in (10, 17, 25):
            dy, dx = np.rint(length * np.array([np.sin(theta), np.cos(theta)])).astype(
                int
            )
            side1 = np.roll(response, (dy, dx), (0, 1))
            side2 = np.roll(response, (-dy, -dx), (0, 1))
            shoulder = np.minimum(side1, side2)
            np.maximum(best, shoulder - 0.8 * response, out=best)
    return smooth(best, 1.8)


def maps(im):
    enhanced = cv.createCLAHE(clipLimit=2, tileGridSize=(8, 8)).apply(im)
    bh = cv.morphologyEx(
        enhanced,
        cv.MORPH_BLACKHAT,
        cv.getStructuringElement(cv.MORPH_ELLIPSE, (29, 29)),
    )
    bh = smooth(bh, 1.8)
    mask = cv.threshold(bh, 0, 1, cv.THRESH_BINARY + cv.THRESH_OTSU)[1]
    radius = cv.distanceTransform(mask, cv.DIST_L2, 5)
    frangi = vesselness(enhanced)
    return [
        gap_score(bh.astype(np.float32)),
        gap_score(radius),
        gap_score(smooth(frangi, 1.6)),
    ]


def temporal(frames, scores):
    # Track candidate sites to the two other frames and require persistent signal.
    yy, xx = np.mgrid[:512, :512].astype(np.float32)
    evidence = [scores[0]]
    for target, joint in zip(frames[1:], scores[1:], strict=True):
        flow = cv.calcOpticalFlowFarneback(
            frames[0], target, None, 0.5, 5, 31, 5, 7, 1.5, 0
        )
        evidence.append(
            cv.remap(
                cv.dilate(joint, np.ones((9, 9), np.uint8)),
                xx + flow[:, :, 0],
                yy + flow[:, :, 1],
                cv.INTER_LINEAR,
            )
        )
    return 0.5 * evidence[0] + 0.25 * (evidence[1] + evidence[2])


def predict(path):
    im = cv.imread(str(path), cv.IMREAD_GRAYSCALE)
    frames = [np.ascontiguousarray(view) for view in np.hsplit(im, 3)]
    heat = [maps(frame) for frame in frames]
    combined = [sum(a / (np.percentile(a, 99.8) + 1e-6) for a in row) for row in heat]
    # Soft central prior, excluding the roll-around and collimated margins.
    yy, xx = np.mgrid[:512, :512]
    prior = np.exp(-((xx - 256) ** 2 + (yy - 220) ** 2) / (2 * 150**2))
    prior[:32] = prior[-32:] = prior[:, :32] = prior[:, -32:] = 0
    for score in [*heat[0], temporal(frames, combined)]:
        y, x = np.unravel_index(np.argmax(score * prior), score.shape)
        # Peak prominence is the confidence of this run's candidate.
        value = float((score * prior)[y, x] / (np.percentile(score, 99.5) + 1e-6))
        yield [int(x), int(y)], value


def triage(estimates):
    # Unsupervised Otsu split across runs. No class counts or thresholds from labels.
    scores = np.asarray([pair[1] for pair in estimates.values()])
    scaled = np.round(255 * (scores - scores.min()) / (np.ptp(scores) + 1e-9)).astype(
        np.uint8
    )
    threshold, _ = cv.threshold(
        scaled.reshape(-1, 1), 0, 1, cv.THRESH_BINARY + cv.THRESH_OTSU
    )
    return {
        k: pair[0] if s > threshold else None
        for (k, pair), s in zip(estimates.items(), scaled, strict=True)
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("assets", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    cv.setNumThreads(1)
    args.out.mkdir(parents=True, exist_ok=True)
    queries = json.loads((args.assets / "queries.json").read_text())
    methods = {name: {} for name in ("blackhat", "width", "frangi", "temporal")}
    for k, points in queries.items():
        q = np.asarray(points)
        raw = cv.imread(str(args.assets / "images" / (k + ".png")), cv.IMREAD_GRAYSCALE)
        enhanced = cv.createCLAHE(clipLimit=2, tileGridSize=(8, 8)).apply(raw)
        spatial = cdist(q, q)
        skeleton = path_distances(skeleton_response(enhanced), q)
        tubes = path_distances(vesselness(enhanced), q)
        fused = sum(d / np.max(d) for d in (spatial, skeleton, tubes))
        for batch, d in zip(
            methods.values(), (spatial, skeleton, tubes, fused), strict=True
        ):
            batch[k] = anatomy(q, d)
    estimates = {name: {} for name in methods}
    for path in sorted((args.assets / "images").glob("L*.png")):
        for table, pair in zip(estimates.values(), predict(path), strict=True):
            table[path.stem] = pair
    for name, pred in methods.items():
        pred.update(triage(estimates[name]))
        (args.out / f"{name}.json").write_text(json.dumps(pred, indent=2) + "\n")


if __name__ == "__main__":
    main()
