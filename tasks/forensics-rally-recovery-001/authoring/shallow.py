"""Cheap feature tests with the correct A parent of every B record supplied.

Run with Python, PyAV and NumPy: python shallow.py /path/to/task
No oracle output, source, or cached features are used. No answers are written.
"""

import argparse
import json
from pathlib import Path

import av
import numpy as np


def extract(path, records, slots):
    """Use the supplied MOVs directly. Index compressed sizes by presentation time."""
    sizes, images, hist, pcm = {}, [], [], []
    with av.open(str(path)) as source:
        for stream in source.streams:
            stream.thread_count = 1
        for packet in source.demux():
            if packet.stream.type == "video" and packet.pts is not None:
                sizes[packet.pts] = packet.size
            for frame in packet.decode():
                if isinstance(frame, av.AudioFrame):
                    pcm.append(frame.to_ndarray().ravel())
                    continue
                assert frame.format.name == "yuv420p"
                planes = frame.to_ndarray().ravel()
                n = frame.height * frame.width
                y, u, v = np.split(planes, [n, n + n // 4])
                thumb = y.reshape(16, 16, 36, 30).mean(axis=(1, 3))
                images.append((frame.pts, thumb.ravel()))
                hist.append(
                    np.concatenate(
                        [np.bincount(c >> 3, minlength=32) / c.size for c in (y, u, v)]
                    )
                )

    assert len(sizes) == len(images) == records * slots
    assert [t for t, _ in images] == sorted(sizes)
    audio = np.concatenate(pcm).astype(float).reshape(records, slots, 1920)
    data = {
        "log_bytes": np.log([sizes[t] for t, _ in images]),
        "thumbnail": np.array([x for _, x in images]),
        "hist_YUV": np.sqrt(np.array(hist)),
    }
    for bins in (1, 8, 32):
        parts = audio.reshape(records, slots, bins, -1)
        data[f"log_RMS_{bins}"] = np.log1p(np.sqrt(np.mean(parts**2, axis=-1)))
    return {k: x.reshape(records, slots, -1) for k, x in data.items()}


def centered(x):
    residual = x - x.mean(axis=1, keepdims=True)
    return residual / np.maximum(residual.std(axis=(1, 2), keepdims=True), 1e-12)


def distances(x, y, offsets, normalize):
    """Compare every B block with every possible two-slot start in its A parent."""
    if normalize:
        x, y = centered(x), centered(y)
    cost = np.zeros((21, 7, 20))
    for i in offsets:
        a = x[:, None, i : i + 20]
        b = y[:, i::2, None]
        cost += np.mean((a - b) ** 2, axis=-1)
    return cost


def legal(cost):
    """Globally minimize total cost over seven disjoint two-slot placements."""
    r, k, n = cost.shape
    masks = np.arange(1 << k)
    best = np.full((r, n + 2, len(masks)), np.inf)
    best[:, :, 0] = 0
    action = np.full((r, n, len(masks)), -1, dtype=int)
    for t in range(n - 1, -1, -1):
        current = best[:, t]
        current[:] = best[:, t + 1]
        for j in range(k):
            bit = 1 << j
            use = masks[masks & bit != 0]
            option = cost[:, j, t, None] + best[:, t + 2][:, use ^ bit]
            improves = option < current[:, use]
            current[:, use] = np.minimum(current[:, use], option)
            action[:, t][:, use] = np.where(improves, j, action[:, t][:, use])
    pred = np.full((r, k), -1, dtype=int)
    for row in range(r):
        mask, t = (1 << k) - 1, 0
        while mask:
            j = action[row, t, mask]
            if j >= 0:
                pred[row, j] = t
                mask ^= 1 << j
                t += 2
            else:
                t += 1
        assert len({s + d for s in pred[row] for d in (0, 1)}) == 2 * k
    return pred


def main(task):
    media = task / "environment" / "assets"
    a = extract(media / "A.mov", 22, 21)
    b = extract(media / "B.mov", 21, 14)
    # Grant exact parent links. Only compare with the hidden starts after prediction.
    chain = json.loads((task / "tests" / "gt.json").read_text())["chain"]
    pairs = sorted(zip(chain[:-1], chain[1:]), key=lambda z: z[0][1])
    assert [row[1] for row, _ in pairs] == list(range(1, 22))
    tests = [
        ("log_bytes", (0, 1), True),
        ("log_bytes", (1,), True),
        ("thumbnail", (0,), False),
        ("thumbnail", (0,), True),
        ("hist_YUV", (0,), False),
        ("hist_YUV", (0, 1), True),
        ("log_RMS_1", (0, 1), False),
        ("log_RMS_1", (0, 1), True),
        ("log_RMS_8", (0, 1), False),
        ("log_RMS_32", (0, 1), False),
    ]
    print(
        "Granted exact parents. Hits out of 147 starts and 21 full sets per modality."
    )
    print("feature        offsets centered   nearest   disjoint   full_sets")
    for name, offsets, normalize in tests:
        audio = name.startswith("log_RMS")
        parents = [(nxt if audio else row)[0] - 1 for row, nxt in pairs]
        cost = distances(a[name][parents], b[name], offsets, normalize)
        nearest = cost.argmin(axis=2)
        feasible = legal(cost)
        key = np.array([row[3 if audio else 2] for row, _ in pairs])
        hits = feasible == key
        which = "".join(map(str, offsets))
        print(
            f"{name:14s} {which:7s} {str(normalize):8s} "
            f"{(nearest == key).sum():8d} {hits.sum():10d} {hits.all(axis=1).sum():11d}"
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task", type=Path)
    main(parser.parse_args().task)
