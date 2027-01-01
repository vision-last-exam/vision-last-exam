"""Compare masked hand motion with relative layer changes on a puzzle cube."""

import cv2 as cv
import numpy as np

from cube import colors

cv.setNumThreads(1)
FRAMES = 240


def progress(n):
    half = round(n / 2)
    return np.linspace([2, half + 2], [half - 2, n - 2], FRAMES, axis=1)


def observed(clip):
    # Motion at the whole hand and separately in each quadrant. Center the
    # finite differences so reversing time also reverses this descriptor.
    t, h, w = clip.shape
    parts = []
    channel = clip.astype(np.float32) / 255
    for lag in (1, 3):
        delta = np.abs(channel[lag:] - channel[:-lag])
        per_quadrant = (
            delta.reshape(t - lag, 2, h // 2, 2, w // 2)
            .mean((2, 4))
            .reshape(t - lag, 4)
        )
        v = np.column_stack([delta.mean((1, 2)), per_quadrant])
        d = lag // 2
        v = np.pad(v, ((d, d), (0, 0)), mode="edge")
        parts.append(0.5 * (np.vstack([v[0], v]) + np.vstack([v, v[-1]])))
    return np.concatenate(parts, 1).astype(np.float64)


def read_video(path, clips):
    cap = cv.VideoCapture(str(path))
    try:
        out = []
        for _ in range(clips):
            frames = []
            for _ in range(FRAMES):
                ok, image = cap.read()
                if not ok:
                    raise ValueError("Incomplete video")
                frames.append(image[:, :, 1])
            out.append(observed(np.stack(frames)))
        assert not cap.read()[0]
    finally:
        cap.release()
    return np.stack(out)


def indicators(log):
    # A whole-cube regrip changes which side is presented to the camera.
    # Group the four side faces, retaining U, D and relative layer changes.
    face = np.array(["URFDLB".index(m[0]) for m in log])
    inverse = np.array([m.endswith("'") for m in log])
    group = np.select([face == 0, face == 3], [0, 1], 2)

    def at_lag(k):
        return np.pad(face[:-k] == face[k:], (0, k))

    flip = np.r_[inverse[:-1] != inverse[1:], False]
    flip2 = np.r_[inverse[:-2] != inverse[2:], False, False]
    same = at_lag(1)
    opposite = np.r_[abs(face[:-1] - face[1:]) == 3, False]
    down_to_side = np.r_[(group[:-1] == 1) & (group[1:] == 2), False]
    side_to_down = np.r_[(group[:-1] == 2) & (group[1:] == 1), False]
    transition = np.select(
        [same, opposite, down_to_side, side_to_down], [0, 1, 2, 3], 4
    )
    pair = 2 * transition + flip
    pair[-1] = 9
    terms = [
        (group, 3),
        (group * 2 + inverse, 6),
        (transition, 5),
        (pair, 10),
        (same, 2),
        (at_lag(2), 2),
        (at_lag(2) + 2 * flip2, 4),
        (at_lag(3), 2),
        (np.r_[~flip[:-1], False], 2),
    ]
    return np.concatenate([np.eye(n)[idx.astype(int)] for idx, n in terms], axis=1)


def standardize(x, floor):
    u = x - x.mean(axis=1, keepdims=True)
    return u / (u.std(axis=1, keepdims=True) + floor)


def predictors(log, width=0.30):
    # A turn i occurs around nominal progress i-1/2.
    u = indicators(log)
    delta = progress(len(log))[:, :, None] + 0.5 - np.arange(1, len(log) + 1)
    return np.concatenate(
        [
            np.exp(-0.5 * ((delta - k) / width) ** 2) @ u
            for k in np.linspace(-1.2, 1.2, 5)
        ],
        axis=-1,
    )


def table(logs, links):
    out = [None] * len(links)
    for i, log in enumerate(logs):
        states = colors(log)
        boundaries = progress(len(log))[:, [0, -1]].astype(int)
        for b in range(2):
            k = int(links[2 * i + b])
            target = boundaries[b, int(k > 0)]
            interval = (b + 1) * (1 if k > 0 else -1)
            out[abs(k) - 1] = [i + 1, interval, *states[target].tolist()]
    return {"states": out}
