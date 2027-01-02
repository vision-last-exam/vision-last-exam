"""Do the same estimates transfer to nearby time windows? No calls to an agent."""

import sys, json
from pathlib import Path
import numpy as np
import cv2
from PIL import Image

root = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(root / "solution"), str(root / "tests")]
import recover as r
import evaluate, build

source = Path(sys.argv[1])
gt = json.loads((root / "tests/gt.json").read_text())
idx = np.array([int(v == "b") for v in gt["fast_files"]])


def stream(name):
    ad = np.genfromtxt(
        source / f"results/ADCP_data/ADCP_{name}.csv", delimiter=",", names=True
    )
    xy = build.station_centres(source / f"videos/{name}_ortho_coord.csv", ad)
    cap = cv2.VideoCapture(str(source / f"videos/{name}.mp4"))
    pieces = []
    for _ in range(864):
        ok, frame = cap.read()
        assert ok
        y = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        pieces.append(
            np.stack(
                [
                    y[v - 28 : v + 28, u - 28 : u + 28]
                    for u, v in np.rint(xy).astype(int)
                ]
            )
        )
    cap.release()
    return np.stack(pieces, 1)


raw = np.stack([stream(b) for b in ["B1", "B2"]])
i = np.arange(17)


def window(start, length):
    return np.concatenate([raw[idx ^ j, i, start : start + length] for j in [0, 1]])


assert np.array_equal(window(0, 288), r.load(root / "environment/assets"))


def combined(clips, pen):
    def graph(x):
        return (
            r.graphs(np.stack([r.feats(a) for a in x]))
            .reshape(8, 4, 17, 17)[:, 1:]
            .mean((0, 1))
        )

    w = np.mean([graph(x) for x in clips], 0) * np.exp(
        -abs(np.subtract.outer(i, i)) / 4
    )
    z, _ = r.find(w)
    m = (z < 0).astype(int)
    scores = np.mean([np.stack([r.scan(q)[1] for q in x]) for x in clips], 0)
    u, v = [r.profile(pen, scores[i + 17 * (m ^ k)]) for k in [0, 1]]
    if u.mean() < v.mean():
        u, v, m = v, u, 1 - m
    return dict(fast_files=["ab"[j] for j in m], fast=u.tolist(), slow=v.tolist())


for start in (0, 288, 576):
    print(
        "Continuous",
        start,
        evaluate.grade(combined([window(start, 288)], 20), gt),
        flush=True,
    )
for start in (0, 72, 144):
    print(
        "Split",
        start,
        evaluate.grade(
            combined([window(start, 144), window(start + 576, 144)], 20), gt
        ),
        flush=True,
    )
