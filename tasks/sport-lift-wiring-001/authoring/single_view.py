"""Single-feature sensitivity with and without a pose atlas.

The optional cache must be created by visual_controls.py. This sweep was a
post-freeze audit. It cannot affect the graded mapping or the reference.
"""
import argparse
import csv
import json
from pathlib import Path
import sys
import warnings

import numpy as np
from scipy.optimize import linear_sum_assignment
from scipy.stats import rankdata


def initial_tracks(task, name, moving):
    # Use only the initial pose. Either sample the same part of the image
    # throughout or move each center by the median forward flow.
    pose = np.loadtxt(task / "solution" / (name + ".txt"))[0, 1:].reshape(12, 2)
    p = pose * (500 / 224) + [110, 100]
    p = p.astype("float32") if moving else np.rint(p)
    grid = np.mgrid[-18:19:9, -18:19:9].reshape(2, -1).T
    room = np.array([(x, y) for x in (54, 108, 612, 666) for y in range(70, 1221, 65)])
    frames = r.frames(task / "environment/assets" / (name + ".mp4"))
    prev = curr = next(frames)
    tracks, background = [], []
    for nxt in frames:
        pts = np.vstack([(p[:, None, :] + grid).reshape(-1, 2), room]).astype("float32")
        flow = np.stack([r.step(curr, v, pts) for v in (prev, nxt)], axis=-1)
        tracks.append(flow[:-len(room)].reshape(12, len(grid), 2, 2))
        background.append(flow[-len(room):])
        if moving:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", RuntimeWarning)
                step = np.nan_to_num(np.nanmedian(tracks[-1][..., 1], axis=1))
            p = (p + step).clip([20, 20], [699, 1259]).astype("float32")
        prev, curr = curr, nxt
    return np.asarray(tracks), np.asarray(background)


def features(m, room, gravity, x):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        median = np.nan_to_num(np.nanmedian(m, axis=2))
        speed = np.linalg.norm(median[..., 1], axis=-1)
        raw = np.nan_to_num(np.nanmedian(m.sum(-1), axis=2))
    v = r.acceleration(m, room)[0]
    return [("speed", speed, abs(x-.5)), ("raw_y", -raw[:, :, 1], x),
            ("stab_y", -v[:, :, 1], x),
            ("raw_norm", np.linalg.norm(raw, axis=-1), abs(x-.5)),
            ("stab_norm", np.linalg.norm(v, axis=-1), abs(x-.5)),
            ("gravity", r.cues(v, gravity)[1], x)]


def run(task, cache, continuous):
    a = np.loadtxt(task / "environment/assets/motion.csv", delimiter=",", skiprows=1) / 100
    rough = np.sqrt(np.mean(np.diff(a, axis=0)**2, axis=0))
    rows = []
    saved = {}

    def record(label, mode, key, scores):
        d = scores.max(0)
        rows.append((label, mode, *key, linear_sum_assignment(-d)[1], r.assignment(d, rough)[1]))

    for name, gravity in (("front", 3.1), ("side", 3.7)):
        for mode in (("continuous",) if continuous else ("fixed", "atlas")):
            if mode in ("fixed", "continuous"):
                m, bg = initial_tracks(task, name, continuous)
            elif cache is None:
                m, bg = r.measure(task / "environment/assets" / (name + ".mp4"),
                                  task / "solution" / (name + ".txt"))
            else:
                with np.load(cache / (name + ".npz")) as z:
                    m, bg = z["main"], z["cam"]
            for feature, x, y in features(m, bg, gravity, a):
                for rank in (False, True):
                    data = rankdata(x, axis=0) / len(x) if rank else x
                    for sigma in (.5, 1., 2., 4.):
                        scores = r.lag_scores(r.smooth(data, sigma), r.smooth(y, sigma * 10 / 3))
                        key = feature, int(rank), sigma
                        record(name, mode, key, scores)
                        if continuous and name == "front":
                            saved[key] = scores
                        if continuous and name == "side":
                            record("mean_views", mode, key, (scores + saved[key]) / 2)
    gt = np.roll(np.array(json.loads((task / "tests/gt.json").read_bytes())["sensors"]) - 1, 6)
    w = csv.writer(sys.stdout, lineterminator="\n")
    w.writerow(["view", "site", "feature", "rank", "sigma", "plain", "calibrated"])
    for *info, p, f in rows:
        w.writerow([*info, int(sum(p == gt)), int(sum(f == gt))])


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("task", type=Path)
    ap.add_argument("--cache", type=Path)
    ap.add_argument("--continuous", action="store_true", help="track the initial centers without resets")
    args = ap.parse_args()
    sys.path.insert(0, str(args.task.resolve() / "solution"))
    import restore as r
    run(args.task, args.cache, args.continuous)
