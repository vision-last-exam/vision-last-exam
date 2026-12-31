"""Match the two image banks to disjoint recordings and the public 787 samples.

Run this after fitting, before discarding scratch arrays. No tests, challenge
raw pose tables, predicted answers or GT are used here.
"""

from pathlib import Path
import sys, json, hashlib
from itertools import pairwise
import cv2 as cv
import numpy as np
from related import available, get_training_sets, read_session

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "solution"))
from reconstruct import crops


def check(library, one, two):
    assets = root / "environment/assets"
    record = json.loads((assets / "recorder.json").read_text())
    public = {a: np.asarray(r).reshape(2, 3) * 1e-6 for a, *r in record["calibration"]}
    assert len(public) == 787 and max(public) < record["starts"][10]
    n = 0
    xc = []
    qc = []
    v = cv.VideoCapture(str(assets / "input.mp4"))
    for t in range(record["starts"][10]):
        assert v.grab()
        if t in public:
            ok, bgr = v.retrieve()
            assert ok
            xc.append(crops(bgr))
            qc.append(public[t])
            n += 1
    v.release()
    assert n == len(public)

    def sha(t):
        return hashlib.sha256(np.ascontiguousarray(t).view(np.uint8)).hexdigest()

    for ix, d in enumerate((one, two), 1):
        q = np.load(d / "labels.npy", allow_pickle=False)
        xx = np.load(d / "views.npy", mmap_mode="r")[: len(q)]
        assert np.array_equal(xx[-n * 3 :], np.repeat(np.array(xc), 3, axis=0))
        assert np.array_equal(q[-n * 3 :], np.repeat(np.array(qc), 3, axis=0))
        obs = []
        for home, m in get_training_sets(library):
            files, b, poses, takes = read_session(home, m)
            keep = available(m, takes)
            step = 5 if ix == 1 else 3
            frame = np.concatenate([np.arange(l, r, step) for l, r in pairwise(b)])
            if ix == 2:
                frame = frame[1::2]
            frame = frame[keep[frame]]
            obs.append(poses[frame][:, [0, 1, 2, 7, 8, 9]].reshape(-1, 2, 3))
        labels = np.concatenate(obs)
        assert np.array_equal(q[: -3 * n], labels)
        yield dict(
            bank=ix,
            extra_by_session=list(map(len, obs)),
            external=len(labels),
            same_recording_distinct=n,
            repeat=3,
            public_last_frame=max(public),
            scored_first_frame=record["starts"][10],
            weighted=len(q),
            training_labels_sha256=sha(q.astype("<f8")),
            training_views_sha256=sha(xx),
        )


if __name__ == "__main__":
    cv.setNumThreads(2)
    for result in check(*map(Path, sys.argv[1:])):
        print(json.dumps(result), flush=True)
