"""Audit whether raw zero-lag stereo similarity alone reveals audio starts."""

import argparse
import json
from pathlib import Path

import av
import numpy as np
from shallow import legal


def pcm(path, records):
    with av.open(str(path)) as container:
        container.streams.audio[0].thread_count = 1
        raw = [f.to_ndarray().ravel() for f in container.decode(audio=0)]
    return np.concatenate(raw).astype(float).reshape(records, -1)


def normalize(blocks):
    centered = blocks - blocks.mean(axis=-1, keepdims=True)
    return centered / np.maximum(1e-9, np.linalg.norm(centered, axis=-1, keepdims=True))


def main(task):
    media = task / "environment" / "assets"
    a = pcm(media / "A.mov", 22)
    b = pcm(media / "B.mov", 21)
    chain = json.loads((task / "tests" / "gt.json").read_text())["chain"]
    pairs = sorted(zip(chain[:-1], chain[1:]), key=lambda z: z[0][1])
    # Give each audio block its correct parent, but withhold the original starts.
    a = a[[nxt[0] - 1 for _, nxt in pairs]]
    a = np.lib.stride_tricks.sliding_window_view(a, 3840, axis=1)[:, ::1920, :]
    b = b.reshape(21, 7, 3840)
    cost = 1 - normalize(b) @ normalize(a).transpose(0, 2, 1)
    predictions = legal(cost)
    key = np.array([row[3] for row, _ in pairs])
    hits = predictions == key
    print("Zero-lag PCM correlation with exact audio parents")
    print(f"Nearest {np.sum(cost.argmin(axis=-1) == key)}/147")
    print(f"Disjoint {hits.sum()}/147")
    print(f"Full sets {hits.all(axis=1).sum()}/21")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task", type=Path)
    main(parser.parse_args().task)
