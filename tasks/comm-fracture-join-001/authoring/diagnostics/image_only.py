"""One-item exploratory controls. Run python3 -B image_only.py from this folder."""
from pathlib import Path
import json
import runpy
import sys

import cv2 as cv
import numpy as np

here = Path(__file__).resolve().parent
task = here.parents[1]
assets = task / "environment/assets"
names = "ABCDEFGH"
cv.setNumThreads(1)
images = {n: cv.imread(str(assets / (n + ".png")), 0) for n in names + "X"}
def body(image, threshold=140):
    binary = (cv.GaussianBlur(image, (5, 5), 0) < threshold).astype("uint8")
    closed = cv.morphologyEx(binary, cv.MORPH_CLOSE, np.ones((7, 7), "uint8"))
    _, labels, stats, _ = cv.connectedComponentsWithStats(closed)
    return (labels == 1 + np.argmax(stats[1:, 4])).astype("uint8")


def strokes(image):
    fine = cv.GaussianBlur(image.astype("float32"), (0, 0), 1.25)
    return np.maximum(0, fine - cv.GaussianBlur(fine, (0, 0), 6))


def rotations(n, mask):
    ink = strokes(images[n]) * cv.erode(mask, np.ones((9, 9), "uint8"))
    for q in range(4):
        m = np.rot90(mask, -q).copy()
        lo, _, w, _ = cv.boundingRect(m)
        yield n + str(q * 90), np.rot90(ink, -q).copy(), m, lo, w, m.argmax(axis=0)


def automatic(n, size):
    # Greedy non-overlapping windows by summed squared high-pass signal.
    m = cv.erode(body(images[n]), np.ones((9, 9), "uint8"))
    energy = (strokes(images[n]) * m) ** 2

    def sums(a):
        ii = cv.integral(a)
        s = size
        return ii[s:, s:] + ii[:-s, :-s] - ii[s:, :-s] - ii[:-s, s:]

    e = sums(energy)
    e[sums(m) < .8 * size ** 2] = -1
    for i in range(3):
        y, x = map(int, np.unravel_index(e.argmax(), e.shape))
        if e[y, x] <= 0:
            return
        yield x, y, size, size
        e[max(y-size+1, 0):y+size, max(x-size+1, 0):x+size] = -1


def match(src, rect, targets, steps):
    x, y, w, h = rect
    sample = strokes(images[src])[y:y+h, x:x+w]
    left, _, span, _ = cv.boundingRect(body(images["X"]))
    center = left + (span - 1) / 2
    offsets = {
        "auto": center - (x + (w-1)/2) if src == "X" else 0}
    scores = {}
    for pose, im, mask, start, width, top in targets:
        if pose[0] == src:
            continue
        for s in steps:
            patch = cv.resize(sample, None, fx=s/10, fy=s/10)
            sim = cv.matchTemplate(im, patch, cv.TM_CCORR_NORMED)
            yy, xx = np.ogrid[:sim.shape[0], :sim.shape[1]]
            yc = yy + patch.shape[0]//2
            xc = xx + patch.shape[1]//2
            dist = yc - top[xc]
            inside = mask[yc, xc].astype(bool)
            for depth, ok in [("all", inside), ("band", inside & (dist >= 65) & (dist <= 155))]:
                col = np.where(ok, sim, -1).max(axis=0)
                for mode, offset in offsets.items():
                    frac = (xc[0] + offset - start) / (width - 1)
                    bins = np.floor(3 * frac).astype(int)
                    for i, third in enumerate("LMR"):
                        peak = float(col[bins == i].max(initial=-1))
                        key = (depth, mode, pose+third)
                        a = scores.setdefault(key, {})
                        a[s] = peak
    return scores


def record(table, params, scores):
    best = sorted(scores, key=lambda k: (-scores[k], k))
    table.append(dict(case=params, first=best[0], second=best[1],
                      score=round(scores[best[0]], 6), runner_up=round(scores[best[1]], 6)))


def automatic_runs(targets, steps):
    auto, crops = [], {}
    for size in (40, 56, 72):
        data = {}
        for src in "X" + names:
            crops[src+str(size)] = list(automatic(src, size))
            data[src] = [match(src, rect, targets, steps) for rect in crops[src+str(size)]]
        for depth in ["all", "band"]:
            for group in ["X", names]:
                values = {}
                for n in group:
                    for a in data[n]:
                        for (d, _, k), v in a.items():
                            if d == depth:
                                values.setdefault(k, []).append(max(v.values()))
                assert len(set(map(len, values.values()))) == 1
                for agg in ["peak", "mean"]:
                    scores = {k: float(max(v) if agg == "peak" else np.mean(v))
                              for k, v in values.items()}
                    record(auto, [size, depth, group, agg], scores)
    return auto, crops


def seams():
    rows = []
    for t in (100, 120, 140, 160, 180):
        mask = body(images["X"], t)
        x, _, w, _ = cv.boundingRect(mask)
        bottom = mask.shape[0]-1-mask[::-1].argmax(axis=0)[x:x+w]
        targets = [p for n in names for p in rotations(n, body(images[n], t))]
        for frac in (.6, .8, 1.):
            for scale in (.9, 1., 1.1):
                k = round(frac*w*scale)
                axis = np.arange(k) - (k-1)/2
                edge = np.interp((w-1)/2 + axis/scale, np.arange(w), bottom) * scale
                raw, detrended = {}, {}
                for pose, _, _, start, width, top in targets:
                    if width < k:
                        continue
                    curves = np.lib.stride_tricks.sliding_window_view(top[start:start+width], k)
                    gap = curves - edge
                    gap -= gap.mean(axis=1, keepdims=True)
                    tilt = (gap @ axis) / (axis @ axis)
                    residual = gap - tilt[:, None]*axis
                    bins = np.floor(3*(np.arange(len(gap))+(k-1)/2)/(width-1))
                    for i, third in enumerate("LMR"):
                        if (bins == i).any():
                            for dest, a in [(raw, gap), (detrended, residual)]:
                                dest[pose+third] = -float(np.sqrt((a[bins == i]**2).mean(1).min()))
                for label, scores in [("raw", raw), ("detrended", detrended)]:
                    record(rows, [t, frac, scale, label], scores)
    return rows


if __name__ == "__main__":
    result = {"seam":seams()}
    targets = [p for n in names for p in rotations(n, body(images[n]))]
    result["auto"], crops = automatic_runs(targets, range(7,14))
    result["wide"], _ = automatic_runs(targets, range(5,16))
    gt = json.loads((task / "tests/gt.json").read_text())
    grade = runpy.run_path(str(task / "tests/evaluate.py"))["grade"]
    for group in ("auto","wide","seam"):
        for row in result[group]:
            k = row["first"]
            row["reward"] = grade(dict(mate=k[0], turn=int(k[1:-1]), third=k[-1]), gt)["reward"]
    result["crops"] = crops
    print(json.dumps(result, indent=1))
