"""Annotated signal probes and vertical obstruction closure for the public movie."""
import json
import os
from pathlib import Path

import cv2
import numpy as np

cv2.setNumThreads(1)
ROOT = Path(os.getenv("VLE_WORKSPACE_DIR", "/workspace"))


def frames():
    v = cv2.VideoCapture(str(ROOT / "build.mp4"), cv2.CAP_FFMPEG,
                         [cv2.CAP_PROP_N_THREADS, 1])
    out = {}
    for t in [13, 50, 89.7, 116, 122]:
        v.set(cv2.CAP_PROP_POS_FRAMES, round(t * 30))
        ok, img = v.read()
        assert ok
        out[t] = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    v.release()
    return out


def hue(img, x, y, r=2):
    h = img[y-r:y+r+1, x-r:x+r+1, 0].astype(float)
    return np.median((h + 20) % 180 - 20)


def colour(img, x, y, r=2):
    # Hue bands from the exposed red, orange, yellow and green faces at 50 s.
    return "ROYG"[np.searchsorted([8.5, 18, 43], hue(img, x, y, r))]


# Bottom to top down each final front column, independent inspection before and
# after the hand covers the roof. The base moves slightly during the last press.
PROBES = {
    89.7: [(40, [148,133,117]), (70, [145,128,114]), (100, [141,126,110])],
    122: [(40, [159,144,128]), (70, [156,141,125]), (100, [153,137,121])]
}


def front(img, probes, dx=0, dy=0, r=2):
    return [''.join(colour(img, x+dx, y+dy, r) for y in ys) for x, ys in probes]


def reconstruct(images):
    # The first row at 13 s is revised. The colour run at 50 s is seen
    # from camera left to right. At 87–90 s it turns away on the left.
    row = [colour(images[50], x, y) for x, y in [(32,96),(64,87),(92,87)]]
    early, late = [front(images[t], PROBES[t]) for t in PROBES]
    assert early == late and late[0][0] == row[-1]
    # One long base brick enters at 70.7 s. Above it the two oranges
    # arrive individually at 76 and 78 s, before the separate rear cap.
    assert late[1][0] == late[2][0]
    assert all(colour(images[t], 67, 108) == 'O' for t in [116,122])
    # Relevant front slice plus the two remaining first-wall base squares.
    bricks, colours = {}, {}
    for x, s in enumerate(late, 1):
        for z, c in enumerate(s, 1):
            p = x, 1, z
            bricks[p] = (2, 1, 1) if p == (3, 1, 1) else p
            colours[p] = c
    for y, c in enumerate(reversed(row), 1):
        p = 1, y, 1
        bricks[p] = p
        colours[p] = c
    return bricks, colours


def repair(bricks, colours, calls):
    targets = {bricks[p] for line, s in calls for p, c in zip(line, s) if colours[p] != c}
    removed = set(targets)
    while True:
        more = {b for (x,y,z), b in bricks.items()
                if any(bricks.get((x,y,k)) in removed for k in range(1,z))}
        if more <= removed:
            return sorted(p for p,b in bricks.items() if b in removed - targets)
        removed |= more


# Transcription of table.wav at 3–7, 58–62 and 85–87 seconds.
# The last two are repeated vertical descriptions of already existing corners.
CALLS = [([(1,y,1) for y in range(1,4)], 'GRG'),
         ([(1,1,z) for z in range(1,4)], 'YGY'),
         ([(3,1,z) for z in range(1,4)], 'YRY')]

if __name__ == "__main__":
    pieces, colours = reconstruct(frames())
    (ROOT / "answer.json").write_text(json.dumps({"extra": repair(pieces, colours, CALLS)}))
