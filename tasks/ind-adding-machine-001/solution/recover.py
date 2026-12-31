"""Measure the actuator cycles and test both phases of each stroke."""
import json
import os
from pathlib import Path

import cv2 as cv
import numpy as np
from scipy.io import wavfile
from scipy.ndimage import find_objects, label

cv.setNumThreads(1)
FPS = 30000 / 1001


def registered(work):
    cap = cv.VideoCapture(str(work / "bench.mp4"), cv.CAP_FFMPEG,
                          [cv.CAP_PROP_N_THREADS, 1])
    imgs = []
    while True:
        ok, im = cap.read()
        if not ok:
            break
        imgs.append(cv.cvtColor(im, cv.COLOR_BGR2GRAY))
    cap.release()
    base = imgs[4]
    # Rectify the slant of the repeated bank of metal parts in frame 4.
    fixed = np.array([[1.03, .04, -3], [-.04, 1.03, 34]], np.float32)
    mask = np.zeros_like(base)
    mask[:98, 240:855] = 255
    mask[164:199, 240:855] = 255
    xy = cv.goodFeaturesToTrack(base, 350, .005, 6, mask=mask)
    stack = []
    for img in imgs:
        q, good, _ = cv.calcOpticalFlowPyrLK(
            base, img, xy, None, winSize=(25, 25), maxLevel=4)
        trans, _ = cv.estimateAffinePartial2D(
            q[good == 1], xy[good == 1], ransacReprojThreshold=3)
        stack.append(cv.warpAffine(img, fixed @ np.vstack((trans, [0, 0, 1])),
                                   (960, 516)))
    return np.array(stack)


def strokes(f, threshold=4):
    # The parallel followers move down, then return. Subtract common
    # motion so that camera shake cannot generate a chord.
    def drop(t, x):
        template = f[4, 62:98, x-21:x+21]
        region = f[t, 35:125, x-30:x+30]
        m = cv.matchTemplate(region, template, cv.TM_CCOEFF_NORMED)
        return cv.minMaxLoc(m)[3][1] - 27

    d = np.array([[drop(t, 367 + 68*j) for j in range(8)] for t in range(len(f))])
    d = d - np.median(d, axis=1, keepdims=True)
    hits = []
    for j in range(8):
        for s, in find_objects(label(d[:, j] >= threshold)[0]):
            if s.stop - s.start >= 2:
                hits.append((s.start, s.stop, j))
    return sorted(hits)


def measure(f, hit, dx=0, dy=0, half=8):
    t, b, j = hit
    h = (t+b)//2
    x, y = 365 + 68*j + dx, 150 + dy
    # Compare the central painted strip across the downstroke.
    patch = f[t-4, y-14:y+14, x-10:x+10]
    region = f[h, y-18:y+18, x-14:x+14]
    lock = cv.matchTemplate(region, patch, cv.TM_CCOEFF_NORMED).max()

    # Fast counter-rotation blurs the vertical pattern of the dial a
    # second time when the follower rises. Compare the minimum gradient
    # during release with both the held and settled levels of this dial.
    def edge(u):
        r = f[u, y-16:y+16, x-half:x+half]
        return cv.Sobel(r, cv.CV_32F, 0, 1).std()

    loss = min(edge(b-1), edge(b), edge(b+1)) / ((edge(h)+edge(b+4))/2)
    return float(lock), float(loss)


def clicks(work):
    fs, a = wavfile.read(work / "bench.wav")
    a = a[:, 0].astype(float)
    return np.array([np.std(a[round(i*fs/FPS):round((i+1)*fs/FPS)])
                     for i in range(round(len(a)*FPS/fs))])


if __name__ == "__main__":
    ws = Path(os.environ.get("VLE_WORKSPACE_DIR", "/workspace"))
    frames = registered(ws)
    hits = strokes(frames)
    sound = clicks(ws)
    # Approximate y of the contacted cap, read visually on the rectified
    # hand strip at each stroke, in order. Multiple fingers overlap on the
    # fourth hit. That row is immaterial because its wheel advances.
    contact_y = [420, 420, 365, None, 320, 366, 365, 366, 318, 366,
                 420, 365, 420, 366, 366, 366, 420, 365, 365]
    answer = set()
    for hit, y in zip(hits, contact_y, strict=True):
        t, b, j = hit
        # A click can lag a visible excursion, and release adds extra
        # sounds. Use a one-sided window, with just one vote per arm cycle.
        pulse = sound[t:t+6]
        assert pulse.max() > 300, "check stroke against microphone"
        same, release = measure(frames, hit)
        print(t, b, j+1, "peak", t + pulse.argmax(),
              "same %.3f release %.3f" % (same, release))
        # These are diagnostic checks for this recording. See the
        # independent before/held/released dial observations in authoring.
        if same > .9 or release < .5:
            digit = 1 + round((470-y)/55)
            answer.add(f"{j+1}{digit}")
    (ws / "answer.json").write_text(json.dumps({"keys": sorted(answer)}) + "\n")
