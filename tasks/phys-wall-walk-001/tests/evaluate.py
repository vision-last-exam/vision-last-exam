import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

PALETTE = np.array([(254,146,39), (253,253,40), (145,253,37),
                    (39,254,38), (39,253,147), (39,253,254),
                    (38,145,253), (40,39,253), (147,38,253)], dtype=np.int16)


def markers(path):
    if path.is_symlink() or not path.is_file() or path.stat().st_size > 8 * 1024**2:
        raise ValueError("invalid file")
    with Image.open(path, formats=["PNG"]) as im:
        if im.size != (1024, 1024) or im.mode != "RGB" or im.n_frames != 1:
            raise ValueError("invalid PNG layout")
        rgb = np.asarray(im, dtype=np.int16)
    y, x = np.nonzero(np.ptp(rgb, axis=2) > 30)
    if not 1080 <= len(x) <= 1980:
        raise ValueError("invalid marker area")
    colors = rgb[y, x]
    centers = []
    matched = np.zeros(len(x), dtype=bool)
    for color in PALETTE:
        hit = np.all(np.abs(colors - color) <= 20, axis=1)
        if not 120 <= hit.sum() <= 220:
            raise ValueError("missing or invalid marker")
        points = np.column_stack((x[hit], y[hit]))
        center = points.mean(axis=0)
        if np.any(np.sum((points - center)**2, axis=1) > 100):
            raise ValueError("dispersed marker")
        centers.append(center)
        matched |= hit
    if not matched.all():
        raise ValueError("unknown color")
    return (np.array(centers) / 1023 - 0.5) * 1.6


def dist(z):
    i, j = np.triu_indices(5, 1)
    return np.linalg.norm(z[i] - z[j], axis=1)


def wrap(a):
    return np.arctan2(np.sin(a), np.cos(a))


def turn(z):
    v = np.diff(z, axis=0)
    heading = np.arctan2(v[:, 1], v[:, 0])
    return wrap(np.diff(heading))


def upper(z, d):
    # Fixes are exact. Each predicted endpoint can shift half a pixel on each axis.
    radius = np.array([1, 2, 2, 1]) * np.sqrt(2) * 0.8 / 1023
    length = np.linalg.norm(np.diff(z, axis=0), axis=1)
    theta = np.arcsin(radius / np.maximum(radius, length))
    theta = np.where(length <= radius, np.pi, theta)
    return np.minimum(np.pi, abs(d) + theta[1:] + theta[:-1])


def grade(path, record):
    p = markers(path)
    g = np.asarray(record["samples"])
    b = np.column_stack([np.interp(np.arange(1, 10) * 25, [0, 83, 166, 249], axis)
                         for axis in np.asarray(record["fixes"]).T])

    def squared(a, b):
        return np.sum((a - b)**2, axis=1).reshape(3, 3).mean(axis=1)

    pg, pb, gb = squared(p, g), squared(p, b), squared(g, b)
    f = np.asarray(record["fixes"])
    details = []
    for i in range(3):
        def segment(x):
            return np.vstack((f[i], x[3*i:3*i+3], f[i+1]))
        pred, truth, line = map(segment, (p, g, b))
        v, w = np.diff(pred, axis=0), np.diff(truth, axis=0)
        dot = (v*w).sum(1)
        cross = np.abs(v[:,0]*w[:,1]-v[:,1]*w[:,0])
        t = turn(truth)
        errors = upper(pred, wrap(turn(pred)-t))
        details.append(dict(
            shape=bool(np.linalg.norm(dist(pred)-dist(truth)) < np.linalg.norm(dist(line)-dist(truth))),
            direction=bool(np.all(dot > cross)),
            turns=bool(np.linalg.norm(errors) < np.linalg.norm(t)),
            angles_deg=np.degrees(np.arctan2(cross, dot)).tolist()))
    legs = np.array([d["shape"] and d["direction"] and d["turns"] for d in details])
    return dict(details=details, legs=legs.tolist(), reward=int(legs.all()),
                rms_m=dict(PG=np.sqrt(pg).tolist(), PB=np.sqrt(pb).tolist(), GB=np.sqrt(gb).tolist()))


def main(work, logs):
    logs.mkdir(parents=True, exist_ok=True)
    (logs / "reward.txt").write_text("0\n")
    gt = json.loads(Path(__file__).with_name("gt.json").read_text())
    clips = {}
    for name in ("walk_a", "walk_b"):
        try:
            clips[name] = grade(work / (name + ".png"), gt[name])
        except Exception:
            clips[name] = dict(reward=0, error="missing or invalid drawing")
    reward = int(all(c["reward"] for c in clips.values()))
    (logs / "report.json").write_text(json.dumps(dict(clips=clips, reward=reward), indent=2))
    (logs / "reward.txt").write_text(str(reward) + "\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
