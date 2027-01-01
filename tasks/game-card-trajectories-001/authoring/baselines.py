"""Shortcut audit on the released videos. See README.md for inputs and usage."""

import argparse
import hashlib
import json
import math
import sys
from pathlib import Path


import av
import cv2 as cv
import numpy as np
from scipy.optimize import linear_sum_assignment

cv.setNumThreads(1)
LETTERS = "ABCDEFGH"


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write(path, data):
    path.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def endpoints(root):
    """Discard source IDs, interior observations and all withheld material."""
    authoring = root / "authoring"
    sys.path.insert(0, str(authoring))
    from export import order, timeline, rearrange, crops

    names = read(authoring / "observations.json")
    points = read(authoring / "centers.json")
    result = {}
    for key, (code, (start, stop, x, y, w, h)) in order().items():
        raw = points[code]
        times = [int(t) for t in raw if start <= int(t) <= stop]
        first, last = min(times), max(times)
        # Clicks use a full-frame 640 x 360 grid. Two sources are 720p.
        scale = 2 if code in ("70", "7830") else 3

        def transform(t):
            p = np.array(sorted(raw[str(t)]), dtype=float)
            return (
                np.rint((scale * p - [x, y]) * [960 / w, 540 / h]).astype(int).tolist()
            )

        frame = timeline(key, [start, stop]).index(first)
        result[key] = dict(
            names=names[code][1].split(),
            start_frame=frame,
            mapping=rearrange(key)[0],
            offsets=crops(key),
            opening=transform(first),
            final=transform(last),
        )
    return result


def container(path):
    with av.open(str(path)) as video:
        st = video.streams.video[0]
        return dict(
            streams=[s.type for s in video.streams],
            codec=st.codec_context.name,
            size=[st.width, st.height],
            frames=st.frames,
            rate=str(st.average_rate),
            duration=st.duration,
            time_base=str(st.time_base),
            start=st.start_time,
            tags=video.metadata,
            video_tags=st.metadata,
        )


def inspect_bytes(path):
    raw = path.read_bytes()
    data = np.frombuffer(raw, np.uint8)
    count = np.bincount(data, minlength=256)
    p = count[count > 0] / len(data)
    return dict(
        bytes=len(raw),
        sha256=hashlib.sha256(raw).hexdigest(),
        byte_mean=float(data.mean()),
        entropy_bits=float(-p @ np.log2(p)),
    )


def byte_guess(path):
    """Four byte chunks, each mapped to a valid rank and suit. No pixel decoding."""
    chunks = np.array_split(np.frombuffer(path.read_bytes(), np.uint8), 4)
    deck = [
        rank + suit for rank in "A 2 3 4 5 6 7 8 9 10 J Q K".split() for suit in "CDHS"
    ]
    return [deck.pop(int(part.sum()) % len(deck)) for part in chunks]


def metadata_guess(meta):
    """Give an identical ordered hand to indistinguishable stream headers."""
    ranks = "A 2 3 4 5 6 7 8 9 10 J Q K".split()
    values = [meta["frames"], meta["duration"], *meta["size"]]
    return [ranks[n % 13] + suit for n, suit in zip(values, "CDHS")]


def motion(path, start_frame, opening, mapping, offsets):
    """Propagate centers with the median of a reseeded 5 by 5 LK grid."""
    grid = np.mgrid[-12:13:6, -12:13:6].reshape(2, -1).T.astype(np.float32)
    centers = np.asarray(opening, dtype=np.float32)
    previous = None
    with av.open(str(path)) as video:
        video.streams.video[0].thread_count = 1
        # Give the competing tracker the true time and crop of every frame.
        frames = {}
        for i, frame in enumerate(video.decode(video=0)):
            k = mapping[i]
            if k < start_frame:
                continue
            x, y = offsets[i]
            img = frame.to_ndarray(format="bgr24")
            frames[k] = cv.copyMakeBorder(
                img, y, 36 - y, x, 64 - x, cv.BORDER_REPLICATE
            )
        for k, frame in sorted(frames.items()):
            gray = cv.cvtColor(frame, cv.COLOR_BGR2GRAY)
            if previous is None:
                opening_image = frame
            else:
                src = (centers[:, None] + grid).reshape(-1, 2)
                dst, status, _ = cv.calcOpticalFlowPyrLK(
                    previous, gray, src, None, winSize=(21, 21), maxLevel=3
                )
                delta = (dst - src).reshape(4, -1, 2)
                for j, valid in enumerate(status.reshape(4, -1).astype(bool)):
                    if valid.any():
                        centers[j] += np.median(delta[j, valid], axis=0)
            previous = gray
        final_image = frame
    return opening_image, final_image, centers


def features(image, centers):
    colors, textures = [], []
    for point in centers:
        patch = cv.getRectSubPix(image, (32, 32), tuple(map(float, point)))
        lab = cv.cvtColor(patch, cv.COLOR_BGR2Lab)
        hist = cv.calcHist([lab], [0, 1, 2], None, [8, 8, 8], [0, 256] * 3)
        colors.append(np.sqrt(hist.ravel() / hist.sum()))
        gray = cv.cvtColor(patch, cv.COLOR_BGR2GRAY).astype(float).ravel()
        centered = gray - gray.mean()
        textures.append(centered / max(np.linalg.norm(centered), 1e-9))
    return np.asarray(colors), np.asarray(textures)


def distances(a, b):
    return np.linalg.norm(np.asarray(a)[:, None] - np.asarray(b)[None], axis=-1)


def assign(names, cost):
    rows, cols = linear_sum_assignment(cost)
    return list(np.asarray(names)[rows[np.argsort(cols)]])


def predict(assets, cues):
    """Only pixel inputs and the frozen endpoint and time concessions are available here."""
    predictions, info = {}, {}
    for key in LETTERS:
        path = assets / (key + ".mp4")
        meta, stats = container(path), inspect_bytes(path)
        info[key] = dict(container=meta, **stats)
        data = cues[key]
        names, opening, final = data["names"], data["opening"], data["final"]
        first, last, lk = motion(
            path, data["start_frame"], opening, data["mapping"], data["offsets"]
        )
        h0, t0 = features(first, opening)
        h1, t1 = features(last, final)
        # These guesses never use another clip's labels or any training examples.
        guesses = {
            "prompt_only": ["AC", "AD", "AH", "AS"],
            "metadata_only": metadata_guess(meta),
            "byte_only": byte_guess(path),
            "opening_order": names,
            "reverse_order": names[::-1],
            "metadata_rotation": list(np.roll(names, meta["frames"] % 4)),
            "byte_size_rotation": list(np.roll(names, stats["bytes"] % 4)),
            "center_displacement": assign(names, distances(opening, final)),
            "color_histogram": assign(names, distances(h0, h1)),
            "texture_correlation": assign(names, 1 - t0 @ t1.T),
            "lucas_kanade": assign(names, distances(lk, final)),
        }
        for label, guess in guesses.items():
            predictions.setdefault(label, {})[key] = guess
        print(key, "predictions frozen", flush=True)
    return dict(files=info, predictions=predictions)


def score(root, frozen):
    """Only this step sees the answer file used by the verifier."""
    truth = read(root / "tests" / "gt.json")
    assert sorted(truth) == list(LETTERS)
    results = {}
    for label, guesses in frozen["predictions"].items():
        hits = {}
        for key in LETTERS:
            assert len(guesses[key]) == len(set(guesses[key])) == 4
            hits[key] = sum(
                a == b for a, b in zip(guesses[key], truth[key]["cards"], strict=True)
            )
        total = sum(hits.values())
        results[label] = dict(
            by_clip=hits,
            positions=total,
            complete=sum(v == 4 for v in hits.values()),
            reward=int(total == 32),
        )
    metadata = [
        json.dumps(v["container"], sort_keys=True) for v in frozen["files"].values()
    ]
    return dict(
        scores=results,
        files=frozen["files"],
        distinct_metadata=len(set(metadata)),
        uniform_permutation_null=dict(
            expected_correct_positions=8, exact_probability=1 / math.factorial(4) ** 8
        ),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["prepare", "predict", "score"])
    parser.add_argument(
        "path", type=Path, help="task root for prepare/score, assets folder for predict"
    )
    args = parser.parse_args()
    if args.action == "prepare":
        write(Path("endpoints.json"), endpoints(args.path))
    elif args.action == "predict":
        write(
            Path("predictions.json"), predict(args.path, read(Path("endpoints.json")))
        )
    else:
        result = score(args.path, read(Path("predictions.json")))
        write(Path("results.json"), result)
        print(json.dumps(result["scores"], indent=2))
