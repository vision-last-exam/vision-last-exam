"""Rebuild both label records from the lossless controller crops only."""
from pathlib import Path
import hashlib
import json
import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
PRIVATE = ROOT / "authoring"


def read(stem):
    path = PRIVATE / (stem + "_pad.mp4")
    expected = json.loads((PRIVATE / "media.json").read_bytes())[stem]
    assert hashlib.sha256(path.read_bytes()).hexdigest() == expected["controller"]["sha256"]
    video = cv2.VideoCapture(str(path))
    frames = []
    while True:
        ok, frame = video.read()
        if not ok:
            break
        frames.append(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY))
    video.release()
    images = np.stack(frames)
    assert images.shape == (600, 88, 134)
    return images


def steering(images):
    j, i = np.mgrid[-9:10, -9:10]
    kernel = np.interp(np.hypot(i, j), [0, 4.8, 5.8, 6.8, 7.8], [35, 35, 45, 40, 6]).astype("f")
    trace = []
    for roi in images[:, 42:71, 20:49]:
        a = np.where(roi < 86, roi, 6).astype("f")
        response = cv2.matchTemplate(a, kernel, cv2.TM_CCOEFF_NORMED)
        _, quality, _, (x, y) = cv2.minMaxLoc(response)
        assert 0 < x < response.shape[1] - 1 and quality > .8
        l, m, r = map(float, response[y, x - 1:x + 2])
        cap = 20 + (x + 9 + 0.5 * (l - r) / (l + r - 2 * m))
        binary = ((roi >= 20) & (roi <= 70)).astype("uint8")
        _, _, stats, centroids = cv2.connectedComponentsWithStats(binary)
        largest = 1 + np.argmax(stats[1:, cv2.CC_STAT_AREA])
        trace.append([cap, 20 + centroids[largest, 0]])
    return np.round(np.clip((np.array(trace) - 34.45) / 4, -1, 1), 1).T


def lever(images, center):
    strip = images[:, 10:27, center - 2:center + 3]
    first = (strip.mean(2) > 129).mean(1)
    other = (strip[:, :, 1:4] > 129).mean((1, 2))
    return np.round(first, 1), np.round(other, 1)


def extract(stem):
    frames = read(stem)
    x, u = steering(frames)
    lt, lt2 = lever(frames, 37)
    rt, rt2 = lever(frames, 96)
    record = np.stack((x, np.round(rt - lt, 1)), axis=1)
    alternate = np.stack((u, np.round(rt2 - lt2, 1)), axis=1)

    def mean(z):
        return np.round(z[18:570].reshape(92, 6, 2).mean(1), 6)

    a, b = mean(record), mean(alternate)
    delta = abs(a - b)
    stats = dict(frames=len(frames), both=int(np.count_nonzero(rt * lt)),
                 mean_abs=delta.mean(0).round(6).tolist(), max_abs=delta.max(0).round(6).tolist())
    return dict(raw=record.tolist(), lt=lt.tolist(), rt=rt.tolist(), curve=a.tolist()), b, stats


if __name__ == "__main__":
    demo, _, stats = extract("sample_chain")
    assert demo == json.loads((ROOT / "environment/assets/demo.json").read_bytes())
    print("demo", stats)
    actual, _, stats = extract("chain")
    assert actual["curve"] == json.loads((ROOT / "tests/gt.json").read_bytes())["curve"]
    print("scored", stats)
