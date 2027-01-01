"""Generic controls. Only image methods get the correct arc IDs as a handicap."""

import itertools
import json
import sys
from pathlib import Path

import cv2 as cv
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "solution"), str(ROOT / "tests")]
from invert import read_image, layer, sector, SEEDS, SKIP, nuclei, groups, lens_axis
from evaluate import check

# Cluster seed coordinates with no image. Try the old x-extrema shortcut.
order = np.argsort(SEEDS[:, 0])
SRC = {k: g for k, g in zip("ABC", groups())}
IDS = {
    k: np.array(
        [i for i in range(len(SEEDS)) if i not in g and not (k == "B" and i == SKIP)]
    )
    for k, g in SRC.items()
}
IDS.update(D=order[-3:], E=order[:5])


def encode(name, pred):
    return [
        [
            int(j + 1),
            *np.rint(q).clip(0, 1023).astype(int).tolist(),
        ]
        for j, q in zip(IDS[name], pred)
    ]


def score(d):
    gt = json.loads((ROOT / "tests/gt.json").read_text())
    hits = 0
    for k in gt:
        byid = {i: np.array([x, y]) for i, x, y in gt[k]}
        hits += sum(
            int(j + 1 in byid and np.linalg.norm(row[-2:] - byid[j + 1]) <= 4.5)
            for j, row in zip(IDS[k], d[k])
        )
    return hits, check(json.dumps(d).encode(), gt)


def no_pixel(sidecars):
    if sidecars:
        extra = [
            f
            for f in (ROOT / "environment/assets").rglob("*")
            if f.suffix.lower() in (".json", ".txt", ".csv")
        ]
        assert not extra
    means = {k: SEEDS[g].mean(0) for k, g in SRC.items()}
    relative = np.empty_like(SEEDS, dtype=float)
    for k, g in SRC.items():
        relative[g] = SEEDS[g] - means[k]
    means.update(D=means["B"] + 155, E=means["B"] - 59)
    return {k: encode(k, relative[IDS[k]] + v) for k, v in means.items()}


def tiles(img, cores, axis):
    out = {}
    centers = {
        "A": cores[0],
        "B": cores[1],
        "C": cores[2],
        "D": np.rint(cores[1] + 205 * axis).astype(int),
        "E": np.rint(cores[1] - 79 * axis).astype(int),
    }
    for name, center in centers.items():
        pad = {"A": 150, "B": 150, "C": 100, "D": 245, "E": 99}[name]
        x, y = center
        a = cv.copyMakeBorder(img, pad, pad, pad, pad, cv.BORDER_CONSTANT)[
            y : y + 2 * pad + 1, x : x + 2 * pad + 1
        ]
        origin = center - pad
        q = np.indices(a.shape)[::-1].reshape(2, -1).T + origin
        ok = np.all((q >= 0) & (q < 1024), axis=1)
        if name in "DE":
            ok &= sector(q, cores[1], axis, name)
        out[name] = (a, ok.reshape(a.shape).astype(np.uint8) * 255, origin)
    return out


def variants(a):
    for label, plane in [
        ("linear", a * 7000),
        ("asinh", 50 * np.arcsinh(a / 0.003) + 8),
        ("highpass", 54 * np.arcsinh(layer(a) / 0.0014) + 85),
    ]:
        yield label, plane.clip(0, 255).astype(np.uint8)


def templates(img, crops):
    for radius in [6, 12, 22]:
        pred = {}
        for k, ids in IDS.items():
            target, mask, shift = crops[k]
            points = []
            for j in ids:
                x, y = SEEDS[j]
                patch = img[y - radius : y + radius + 1, x - radius : x + radius + 1]
                best = -2
                for rot, flip, scale in itertools.product(
                    range(4), [False, True], [0.6, 1, 1.4]
                ):
                    r = round(radius * scale)
                    kernel = cv.resize(
                        np.rot90(patch[:, ::-1] if flip else patch, rot),
                        (2 * r + 1, 2 * r + 1),
                    )
                    corr = cv.matchTemplate(target, kernel, cv.TM_CCOEFF_NORMED)
                    _, v, _, xy = cv.minMaxLoc(corr, mask=mask[r:-r, r:-r])
                    if v > best:
                        best = v
                        match = shift + np.array(xy) + r
                points.append(match)
            pred[k] = encode(k, points)
        yield radius, score(pred)


def features_control(crops, method):
    orb = method == "ORB"
    det = (
        cv.ORB_create(nfeatures=2000, edgeThreshold=10, fastThreshold=6)
        if orb
        else cv.SIFT_create(contrastThreshold=0.015, edgeThreshold=18)
    )
    matcher = cv.BFMatcher(cv.NORM_HAMMING if orb else cv.NORM_L2)

    def features(k, flip=False):
        tile, mask, shift = crops[k]
        if flip:
            tile, mask = cv.flip(tile, 1), cv.flip(mask, 1)
        points, desc = det.detectAndCompute(tile, mask)
        if desc is None or len(points) < 2:
            return None, None
        x = np.float32([p.pt for p in points])
        if flip:
            x[:, 0] = tile.shape[1] - 1 - x[:, 0]
        if method == "RootSIFT":
            desc = np.sqrt(desc / (desc.sum(1, keepdims=True) + 1e-8))
        return x + shift, desc

    data = {(k, f): features(k, f) for k in crops for f in (False, True)}
    pairs = {}
    for src, dst, f in itertools.product(SRC, IDS, [False, True]):
        if src == dst:
            continue
        x, a = data[src, False]
        y, b = data[dst, f]
        if a is None or b is None:
            pairs[src, dst, f] = []
            continue
        hits = matcher.knnMatch(a, b, k=2)
        pairs[src, dst, f] = [
            (m.distance / n.distance, x[m.queryIdx], y[m.trainIdx])
            for m, n in hits
            if n.distance > 0
        ]
    for rho, tol in itertools.product([0.7, 0.8, 0.9, 0.95], [2, 5, 10]):
        pred = {}
        for k, idx in IDS.items():
            q = np.zeros((len(idx), 2))
            for src, known in SRC.items():
                which = np.isin(idx, known)
                if not which.any():
                    continue
                batch = SEEDS[idx[which]]
                to, _, origin = crops[k]
                q[which] = batch - SEEDS[known].mean(0) + origin + to.shape[0] // 2
                best = 0
                for f in [False, True]:
                    kept = [(p, r) for rat, p, r in pairs[src, k, f] if rat < rho]
                    if len(kept) < 3:
                        continue
                    u, v = map(np.float32, zip(*kept))
                    mat, good = cv.estimateAffine2D(
                        u, v, ransacReprojThreshold=tol, maxIters=2500
                    )
                    if mat is not None and np.isfinite(mat).all() and good.sum() > best:
                        best = good.sum()
                        q[which] = np.column_stack([batch, np.ones(len(batch))]) @ mat.T
            pred[k] = encode(k, q)
        yield (rho, tol), score(pred)


def main():
    print("Each test reports (in-tolerance positions, reward).")
    print("Prompt only", score(no_pixel(False)))
    print("Prompt and all non-media sidecars", score(no_pixel(True)))
    gt = json.loads((ROOT / "tests/gt.json").read_text())
    for k in "DE":
        truth = {i - 1 for i, _, _ in gt[k]}
        print(
            "x-extremes membership hits", k, len(truth & set(IDS[k])), "of", len(truth)
        )
        IDS[k] = np.array(sorted(truth))
    image = read_image(ROOT / "environment/assets")
    cores = nuclei(layer(image))
    axis = lens_axis(image, cores[1])
    print(
        "Image baselines get detected nuclei, estimated axis, and the correct arc memberships."
    )
    for label, img in variants(image):
        crops = tiles(img, cores, axis)
        for method in ("templates", "SIFT", "RootSIFT", "ORB"):
            items = (
                templates(img, crops)
                if method == "templates"
                else features_control(crops, method)
            )
            results = list(items)
            print(
                label, method, results, "best", max(v for _, v in results), flush=True
            )


if __name__ == "__main__":
    main()
