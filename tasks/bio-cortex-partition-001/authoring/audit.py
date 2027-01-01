"""Independent route checks and raw membrane contrast at expert contours."""

import argparse
import json
from pathlib import Path

import cv2
import numpy as np
from rebuild import read_volume
from scipy import ndimage as ndi
from scipy.spatial.distance import cdist

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("archive", type=Path)
parser.add_argument("--probe", type=int)
parser.add_argument("--output", type=Path)
args = parser.parse_args()
images, vol = read_volume(args.archive)
root = Path(__file__).resolve().parents[1]
probes = json.loads((root / "environment/assets/probes.json").read_text())
truth = json.loads((root / "tests/gt.json").read_text())["groups"]
target = [int(vol[z, y, x]) for x, y, z in [probes[g[0] - 1] for g in truth]]
bounds = ndi.find_objects(vol)


# Form independent core by direct erosion
def erode(a, r):
    u = np.arange(-r, r + 1)
    k = (u[:, None] ** 2 + u**2 < r * r).astype(np.uint8)
    k = cv2.dilate(k, cv2.getStructuringElement(cv2.MORPH_CROSS, (3, 3)))
    lo = cv2.erode(a, k, borderType=cv2.BORDER_CONSTANT, borderValue=0)
    hi = cv2.dilate(a, k, borderType=cv2.BORDER_CONSTANT, borderValue=0)
    return np.where(lo == hi, lo, 0)


def audit():
    core = np.stack([erode(p.astype(np.uint16), 5) for p in vol])
    print("core voxels", np.sum(core > 0))
    for z in [2, 38]:
        probes9 = erode(vol[z].astype(np.uint16), 9)
        assert all(probes9[y, x] == vol[z, y, x] > 0 for x, y, q in probes if q == z)
    out = np.zeros_like(core)
    for c, grp in zip(target, truth):
        box = bounds[c - 1]
        conn, _ = ndi.label(core[box] == c)
        ids = {
            conn[z - box[0].start, y - box[1].start, x - box[2].start]
            for x, y, z in [probes[k - 1] for k in grp]
        }
        assert len(ids) == 1 and 0 not in ids
        out[box][conn == ids.pop()] = c
    return out


def contours(slc, core):
    # Inner contour pixels for IDs whose verified route reaches this plane.

    x = slc.astype(np.uint16)
    kernel = cv2.getStructuringElement(cv2.MORPH_CROSS, (3, 3))
    lower = cv2.erode(x, kernel, borderType=cv2.BORDER_CONSTANT, borderValue=0)
    upper = cv2.dilate(x, kernel, borderType=cv2.BORDER_CONSTANT, borderValue=0)
    border = (lower != upper) & (x != 0)

    return np.where(border & np.isin(x, np.unique(core)), x, 0)


def band(out):
    res = np.zeros((41, vol.max() + 1, 9))
    cnt = np.zeros((41, vol.max() + 1))
    for z in range(len(vol)):
        raw = images[z].astype(np.float32)
        f = (
            cv2.GaussianBlur(raw, (0, 0), 5) - cv2.GaussianBlur(raw, (0, 0), 1)
        ) / raw.std()
        edge = contours(vol[z], out[z])
        edge[:10] = edge[-10:] = edge[:, :10] = edge[:, -10:] = 0
        y, x = np.nonzero(edge)
        l = edge[y, x]
        cnt[z] = np.bincount(l, minlength=len(cnt[z]))
        for t, (dy, dx) in enumerate(
            (i, j) for i in [-10, 0, 10] for j in [-10, 0, 10]
        ):
            res[z, :, t] = np.bincount(
                l, weights=f[y + dy, x + dx], minlength=len(cnt[z])
            )
    scores = res[:, target]
    weights = cnt[:, target]
    sg = scores.sum(axis=0) / weights.sum(axis=0)[:, None]
    delta = sg[:, 4] - np.max(np.delete(sg, 4, axis=1), axis=1)
    print(
        "scores",
        sg.mean(axis=0),
        "min",
        sg[:, 4].min(),
        "hits",
        sum(delta > 0),
        "min gap",
        delta.min(),
        "mean",
        delta.mean(),
        "median",
        np.median(delta),
    )
    print(
        "weakest ids",
        [
            (truth[i], round(delta[i], 4), round(sg[i, 4], 4))
            for i in np.argsort(delta)[:10]
        ],
    )
    print(
        "sections",
        np.sum(weights > 0),
        np.sum(scores[:, :, 4] > 0),
        np.sum(scores[:, :, 4] > np.max(np.delete(scores, 4, axis=2), axis=2)),
        np.median(weights),
    )
    print("bulk", scores.sum(axis=(0, 1)) / weights.sum())


def controls():
    p = np.array(probes)
    ids = vol[p[:, 2], p[:, 1], p[:, 0]]
    for z in [2, 38]:
        a = p[:, 2] == z
        dist = cdist(p[a, :2], p[~a, :2])
        same = ids[a, None] == ids[~a][None, :]
        ranked = np.take_along_axis(same, np.argsort(dist), axis=1)
        print(
            "Plane",
            z,
            "nearest hits",
            ranked[:, 0].sum(),
            "median rank",
            np.median(np.argmax(ranked, axis=1) + 1),
        )
        print(
            "Median displacement", np.median(np.where(same, dist, np.inf).min(axis=1))
        )


def review(probe, folder, out):
    x, y, z = probes[probe - 1]
    cell = vol[z, y, x]
    folder.mkdir(parents=True, exist_ok=True)
    for z, plane in enumerate(vol):
        raw = images[z]
        rgb = cv2.cvtColor(raw, cv2.COLOR_GRAY2BGR)
        ink = rgb.copy()
        for mask, color in [
            (plane == cell, (0, 210, 255)),
            (out[z] == cell, (255, 170, 0)),
        ]:
            lines, _ = cv2.findContours(
                mask.astype(np.uint8), cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE
            )
            cv2.drawContours(ink, lines, -1, color, 1)
        for k, (x, y, q) in enumerate(probes, 1):
            if z == q and plane[y, x] == cell:
                cv2.circle(ink, (x, y), 5, (170, 0, 255), 2)
                cv2.putText(
                    ink,
                    str(k),
                    (max(0, x - 20), max(20, y - 7)),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.55,
                    (170, 0, 255),
                    2,
                )
        cv2.imwrite(str(folder / f"p{probe}_s{z:02}.png"), np.hstack([rgb, ink]))


if __name__ == "__main__":
    cv2.setNumThreads(1)
    for z, frame in enumerate(images):
        assert np.array_equal(
            frame, cv2.imread(str(root / f"environment/assets/s{z:02}.png"), 0)
        )
    assert len(set(target)) == 111
    data = audit()
    print("All routes verified")
    controls()
    band(data)
    if args.probe:
        review(args.probe, args.output, data)
