"""Check the settled cells on the full recording without using rail or solution."""
import json
from pathlib import Path
import sys
import cv2
import numpy as np

cv2.setNumThreads(1)
anchors = json.loads(Path(__file__).with_name("anchors.json").read_text())
source = cv2.VideoCapture(sys.argv[1], cv2.CAP_FFMPEG, [cv2.CAP_PROP_N_THREADS, 1])
history = {}
for t in range(max(map(int, anchors)) + 1):
    assert source.grab()
    if str(t) not in anchors:
        continue
    success, frame = source.retrieve()
    assert success
    H = cv2.getPerspectiveTransform(np.float32([[0, 5], [0, 0], [6, 5], [6, 0]]),
                                    np.float32(anchors[str(t)]))
    centers = np.rint(cv2.perspectiveTransform(
        np.float32([[(x, y) for x in range(7) for y in range(6)]]), H)[0]).astype(int)
    snapshots = []
    for radius in (4, 6, 8):
        samples = np.array([np.median(frame[y-radius:y+radius+1, x-radius:x+radius+1],
                                      axis=(0, 1)) for x, y in centers], dtype=np.uint8)
        hsv = cv2.cvtColor(samples[None, :, :], cv2.COLOR_BGR2HSV)[0]
        snapshot = {divmod(i, 6): ('Y' if 15 <= h < 36 else 'R')
                    for i, (h, s, v) in enumerate(hsv) if s >= 140 and v > 60}
        snapshots.append(snapshot)
    assert snapshots[0] == snapshots[1] == snapshots[2], (t, snapshots)
    new = set(snapshot) - set(history)
    assert all(snapshot.get(p) == colour for p, (colour, _) in history.items())
    assert len(new) <= 2
    while new:
        expected = 'Y' if len(history) % 2 else 'R'
        (p,) = [p for p in new if snapshot[p] == expected]
        x, y = p
        assert not y or (x, y-1) in history
        history[p] = (expected, len(history) + 1)
        print(len(history), t, expected, x+1, y+1)
        new.remove(p)

# Enumerate every possible winning segment. Time of birth is its latest drop.
lines = []
for x, y in history:
    for dx, dy in [(1, 0), (0, 1), (1, 1), (1, -1)]:
        cells = [(x + i*dx, y + i*dy) for i in range(4)]
        if all(p in history and history[p][0] == history[x, y][0] for p in cells):
            ids = [history[p][1] for p in cells]
            lines.append((max(ids), ids))
print(lines)
first = min(lines)[0]
print(json.dumps({"moves": sorted({i for time, ids in lines if time == first for i in ids})}))
