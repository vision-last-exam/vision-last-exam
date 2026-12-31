"""Second detector. The same held-out takes are excluded at every sampling rate."""

import argparse, json
from pathlib import Path
import numpy as np
import cv2 as cv
from codec import compressed
from related import get_training_sets
from refit import calibrate, crops, train, root


def collect2(library, save_to):
    public = root / "environment/assets"
    record = json.loads((public / "recorder.json").read_text())
    anchors = {a: r for a, *r in record["calibration"]}
    camera = calibrate(anchors)
    assert max(anchors) < record["starts"][10]
    sources = get_training_sets(library)
    estimated = sum(meta["frames"] // 6 + 5 for d, meta in sources) + len(anchors) * 3
    x = np.lib.format.open_memmap(
        save_to / "views.npy", mode="w+", dtype="uint8", shape=(estimated, 2, 96, 96, 3)
    )
    target = []

    def add(im, y):
        x[len(target)] = crops(im)
        target.append(y)

    for d, meta in sources:
        video, rows, keep = compressed(d, meta, save_to)
        q = rows[:, [0, 1, 2, 7, 8, 9]].reshape(-1, 2, 3)
        vid = cv.VideoCapture(str(video))
        assert int(vid.get(7)) == len(rows)
        for j in range(len(rows)):
            assert vid.grab()
            if j % 2 == 1 and keep[j]:
                ok, frame = vid.retrieve()
                assert ok
                add(frame, q[j])
        assert not vid.grab()
        vid.release()
        print(meta["id"], "cumulative frames", len(target), flush=True)
    cap = cv.VideoCapture(str(public / "input.mp4"))
    for k in range(max(anchors) + 1):
        assert cap.grab()
        if k in anchors:
            ok, bgr = cap.retrieve()
            assert ok
            for _ in range(3):
                add(bgr, np.asarray(anchors[k]).reshape(2, 3) * 1e-6)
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


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("reference", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--stage", choices=("collect", "fit", "both"), default="both")
    args = parser.parse_args()
    cv.setNumThreads(2)
    if args.stage != "fit":
        args.output.mkdir()
        collect2(args.reference, args.output)
    if args.stage != "collect":
        train(args.output, args.output / "model", 8000, 10000, 91)
