"""Fit a detector on recordings of other trials and the public calibration frames."""

import argparse, json, sys
from pathlib import Path
import numpy as np
import cv2 as cv
from related import read_session, get_training_sets, available

root = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(root / "solution"), str(root / "authoring")]
from calibrate import calibrate
from reconstruct import crops
from retrain import train_prior, train_landmarks


def collect(library, save_to, session_count=2, frame_step=6, repeat=3):
    public = root / "environment/assets"
    record = json.loads((public / "recorder.json").read_text())
    anchors = {a: r for a, *r in record["calibration"]}
    camera = calibrate(anchors)
    assert max(anchors) < record["starts"][10]
    sources = get_training_sets(library)[:session_count]
    estimated = (
        sum(meta["frames"] // frame_step + 4 for d, meta in sources)
        + len(anchors) * repeat
    )
    x = np.lib.format.open_memmap(
        save_to / "views.npy", mode="w+", dtype="uint8", shape=(estimated, 2, 96, 96, 3)
    )
    target = []

    def record_pair(f, y):
        x[len(target)] = crops(f)
        target.append(y)

    for d, meta in sources:
        videos, b, rows, episodes = read_session(d, meta)
        keep = available(meta, episodes)
        q = rows[:, [0, 1, 2, 7, 8, 9]].reshape(-1, 2, 3)
        for j, video in enumerate(videos):
            start, end = b[j : j + 2]
            vid = cv.VideoCapture(str(video))
            assert int(vid.get(cv.CAP_PROP_FRAME_COUNT)) == end - start
            for k in range(end - start):
                assert vid.grab()
                if k % frame_step == 0 and keep[start + k]:
                    ok, frame = vid.retrieve()
                    assert ok
                    small = cv.resize(frame, (320, 180), interpolation=cv.INTER_AREA)
                    record_pair(small, q[start + k])
            assert not vid.grab()
            vid.release()
            print(meta["id"], j, "cumulative frames", len(target), flush=True)
    cap = cv.VideoCapture(str(public / "input.mp4"))
    for k in range(max(anchors) + 1):
        assert cap.grab()
        if k in anchors:
            ok, bgr = cap.retrieve()
            assert ok
            for _ in range(repeat):
                record_pair(bgr, np.asarray(anchors[k]).reshape(2, 3) * 1e-6)
    cap.release()
    x.flush()
    (save_to / "camera.json").write_text(json.dumps(camera.tolist(), indent=2) + "\n")
    np.save(save_to / "labels.npy", np.array(target))
    print(
        "weighted training set",
        len(target),
        "public calibration frames",
        len(anchors),
        flush=True,
    )


def train(save_to, model, prior, landmarks, seed):
    if not model.exists():
        model.mkdir()
    x = np.load(save_to / "views.npy", mmap_mode="r")
    q = np.load(save_to / "labels.npy", allow_pickle=False)
    c = (save_to / "camera.json").read_text()
    (model / "camera.json").write_text(c)
    v = x[: len(q)].reshape(-1, 96, 96, 3)
    if prior:
        train_prior(v, q, model, steps=prior, seed=2952 + seed)
    if landmarks:
        train_landmarks(
            v, q, np.asarray(json.loads(c)), model, steps=landmarks, seed=8125 + seed
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("reference", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--sessions", type=int, default=2)
    parser.add_argument("--stride", type=int, default=5)
    parser.add_argument("--repeat", type=int, default=3)
    parser.add_argument("--prior", type=int, default=8000)
    parser.add_argument("--landmarks", type=int, default=10000)
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args()
    cv.setNumThreads(2)
    args.output.mkdir()
    collect(args.reference, args.output, args.sessions, args.stride, args.repeat)
    train(args.output, args.output / "model", args.prior, args.landmarks, args.seed)
