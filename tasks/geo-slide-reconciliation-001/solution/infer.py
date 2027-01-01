"""Relate a scalar speed profile to a moving central strip, after reading the side views."""

import numpy as np
from pathlib import Path
from PIL import Image
import sys, csv, json
import cv2
from scipy.ndimage import uniform_filter
from scipy.optimize import linear_sum_assignment

# Visual readings from the independent side-view trials. See derivation.md.
PARALLEL = np.array([0, 1, 0, 1, 1, 0, 0, 1, 1, 0, 0, 1])
TRANSVERSE = np.array([1, 0, 1, 0, 1, 0, 1, 1, 0, 1, 0, 1])


def read(root):
    with (root / "profiles.csv").open() as f:
        rows = list(csv.reader(f))
    g = np.array([[float(z) if z else np.nan for z in row[1:]] for row in rows[3:]]).T
    q = np.array([[int(s) for s in t[1:]] for t in rows[1:3]])
    m = np.stack(
        [
            np.array(Image.open(root / f"run_{j:02}_plan.webp").convert("L")).reshape(
                19, 144, 640
            )
            for j in range(1, 13)
        ]
    )
    return q, g, m


def motion(frames, w=19):
    cv2.setNumThreads(1)
    fields = []
    for s in frames:
        v = np.array(
            [
                cv2.calcOpticalFlowFarneback(a, b, None, 0.5, 3, w, 3, 7, 1.5, 0)
                for a, b in zip(s, s[1:])
            ]
        )
        fields.append(v[:, 27:118, :, 0] / 4)
    return np.stack(fields)


def measure(q, g, v, band=8, smooth=4, mode="both", strength=True):
    # Evaluate a strip through the centre, allowing for the spatial average of a PIV window.
    # Use cell centres corresponding to two image pixels per measured interval.
    rows = np.arange(-40, 41, 5) + 46
    vel = uniform_filter(v, size=(1, 1, smooth, 5))[
        :, :, rows[abs(rows - 45) < band], :600
    ]
    u = vel[:, :, :, 1::2]
    mask = np.isfinite(g)
    y = np.nan_to_num(g)
    x = u.reshape(-1, 300).astype(float)
    energy = (x * x) @ mask.astype(float).T
    dot = x @ y.T
    if strength:
        # Single gain within this profile. Do not shift, stretch or permute its horizontal axis.
        gain = np.maximum(0, dot) / energy.clip(0.01)
    else:
        gain = np.full_like(dot, 850 * 0.89033 / (299 * 2))
    mse = ((y * y).sum(1) - 2 * gain * dot + gain * gain * energy) / mask.sum(1)
    error = np.sqrt(mse.clip(0)).reshape(u.shape[:-1] + (12,)).min(2)
    if mode in ("both", "parallel"):
        error += 10 * (PARALLEL[:, None, None] != q[0][None, None, :])
    if mode in ("both", "transverse"):
        error += 10 * (TRANSVERSE[:, None, None] != q[1][None, None, :])
    return error


def order(m):
    i, j = linear_sum_assignment(m)
    return float(m[i, j].mean()), "".join("ABCDEFGHIJKL"[k] for k in j)


def pick(m):
    joint = min((order(m[:, j]), j) for j in range(m.shape[1]))
    return joint, order(m.min(1))


def features(x, m=0):
    x = x.astype(np.float32)
    # Polarity of edge response changes between shaded rock and topography.
    a = cv2.GaussianBlur(x, (0, 0), 0.9)
    b = cv2.Sobel(a, cv2.CV_32F, 1, 0)
    c = cv2.Sobel(a, cv2.CV_32F, 0, 1)
    h = b * b + c * c
    v = np.stack([b * b, c * c, 1.414 * b * c], axis=2) / (50**2 + h[:, :, None])
    if m == 1:
        v = np.sqrt(h)[:, :, None]
    elif m == 2:
        v = (x > 32)[:, :, None].astype(np.float32)
    elif m == 3:
        v = (np.sum(v[:, :, :2], axis=2))[:, :, None]
    return cv2.GaussianBlur(v, (0, 0), 1.55)


def finalscore(frames, heights, scale=0.5, m=0):
    # Nominal plan width about 0.95 m facing down on a 3 mm height raster.
    a = [
        features(
            cv2.resize(u, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA), m
        )
        for u in frames
    ]
    b = [features(h, m) for h in heights]
    results = []
    for x in a:
        search = x[int(30 * scale) : int(450 * scale), int(75 * scale) :]
        row = []
        for y in b:
            # Crop the height image to the first 675 mm, central 420 mm.
            z = y[26:166, :225]
            r = cv2.matchTemplate(search, z, cv2.TM_CCOEFF_NORMED)
            v, w = np.unravel_index(r.argmax(), r.shape)
            row.append((r[v, w], v + int(30 * scale) - 26, w + int(75 * scale)))
        results.append(np.array(row))
    return np.array(results)


def geometry(root):
    frames = [
        np.array(Image.open(p).convert("L"))
        for p in sorted(root.glob("run_*_late.webp"))
    ]
    heights = [
        np.array(Image.open(p).convert("L")) for p in sorted(root.glob("map_*.png"))
    ]
    return frames, heights


def orient(letters, scans):
    pair = dict(zip(letters, scans))
    return [int(pair[i]) + 1 for i in sorted(pair)]


if __name__ == "__main__":
    root = Path(sys.argv[1])
    q, g, x = read(root)
    z = measure(q, g, motion(x))
    _, (error, labels) = pick(z)
    a, h = geometry(root)
    r = finalscore(a, h, 0.5)
    scores = r[:, :, 0]
    _, col = linear_sum_assignment(-scores)
    print("film to profile", labels, error)
    print("film to map", col + 1)
    solution = json.dumps({"maps": orient(labels, col)})
    print(solution)
    if "--write" in sys.argv:
        (root / "answer.json").write_text(solution + "\n")
