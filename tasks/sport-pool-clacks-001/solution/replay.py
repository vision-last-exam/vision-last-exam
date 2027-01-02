"""A guided measurement for this take. Coordinates are visual checkpoints, not detections."""
import json
import sys
from pathlib import Path

import cv2
import numpy as np
from scipy.io import wavfile


def clacks(samples, ms=20, separation=120):
    # Integrate before comparison. Per-sample peaks would be unreliable here.
    n = 48 * ms
    power = np.square(samples.astype(np.float64)).sum(axis=1)
    acc = np.r_[0, np.cumsum(power)]
    energy = acc[n:] - acc[:-n]
    energy[:172800] = -1
    energy[216000 - n + 1:] = -1
    result = []
    for _ in range(2):
        i = int(energy.argmax())
        # Backtrack to the direct attack rather than the loudest reflection.
        a = i - 48 * 30
        attack = a + np.flatnonzero(power[a:i+n] > 0.25 * power[a:i+n].max())[0]
        result.append((float(attack / 48000), i / 48000, float(energy[i])))
        energy[i-48*separation+1:i+48*separation] = -1
    return result


def read_table(path):
    cv2.setNumThreads(1)
    cap = cv2.VideoCapture(str(path))
    views = {}
    for i in range(259):
        ok, frame = cap.read()
        if not ok:
            raise ValueError("Incomplete recording")
        if i >= 210:
            views[i] = frame
    cap.release()
    return views


def motions(views, y=263, threshold=80):
    # Each window follows a short arc of a visible rim. Use the signed radius
    # to pass from a rim to an approximate projected center at this height.
    def fit(a, b, lo, hi, side, radius, maroon=False):
        locations = []
        for i in range(a, b+1):
            line = views[i][y-3:y+4, lo:hi, 2 if maroon else 1].mean(axis=0)
            hits = np.flatnonzero(line > (threshold - 8 if maroon else threshold))
            if side == "wide":
                # The small disconnected pale number patch on a nearby ball
                # can precede the much wider bright silhouette.
                hits = max(np.split(hits, np.flatnonzero(np.diff(hits) > 1)+1), key=len)
            locations.append(lo + hits[-1 if side == "right" else 0] + radius)
        return np.polyfit(np.arange(a, b+1), locations, 1)

    return {
        "pale": [fit(215, 221, 900, 1210, "right", -54),
                 fit(226, 228, 801, 921, "right", -54),
                 fit(251, 258, 110, 305, "right", -59)],
        "bright": [fit(215, 221, 790, 950, "wide", 58),
                   fit(225, 234, 880, 1210, "right", -58)],
        "dark": [fit(231, 242, 190, 297, "left", 60, True),
                 fit(243, 246, 121, 297, "left", 60, True)]
    }


def identities(views):
    # Compare lit colored areas to broad swatches in this warm room.
    # Observe the two separate pale caps rotating into sight. A lone small
    # round number mark on a solid is insufficient evidence for a stripe.
    def pixel(i, x, y):
        return views[i][y-5:y+6, x-5:x+6, ::-1].mean(axis=(0, 1))

    def cream(rgb):
        r, g, b = rgb
        return r > 150 and g > 90 and b > 60 and r-b < 115

    def numbered(band, cap1, cap2):
        swatches = np.array([[235, 158, 25], [25, 37, 92], [180, 40, 26],
                             [50, 33, 70], [228, 87, 30], [22, 64, 44], [80, 21, 19]])
        color = int(np.linalg.norm(swatches-band, axis=1).argmin()) + 1
        return color + (8 if cream(cap1) and cream(cap2) else 0)

    assert all(cream(pixel(*p)) for p in [(218, 1015, 256), (225, 853, 253),
                                         (230, 690, 245), (252, 211, 255)])
    return {
        "pale": 0,
        "bright": numbered(pixel(217, 890, 271), pixel(210, 854, 246), pixel(240, 1208, 250)),
        "dark": numbered(pixel(235, 270, 258), pixel(232, 270, 218), pixel(241, 263, 276))
    }


def kink(line1, line2):
    slope, offset = line1 - line2
    return float(-offset / slope)


def solve(ws):
    rate, samples = wavfile.read(ws / "room.wav")
    assert rate == 48000
    attacks = clacks(samples)
    views = read_table(ws / "table.mp4")
    lines = motions(views)
    ids = identities(views)
    pale = lines["pale"]
    events = []
    for name in ("bright", "dark"):
        first, last = lines[name]
        t = kink(first, last)
        # Require approximately simultaneous, opposite projected impulses
        # and a feasible center gap in the horizontal projection.
        j = min(range(2), key=lambda i: abs(kink(pale[i], pale[i+1]) - t))
        u, v = pale[j:j+2]
        gap = abs(np.polyval(u-first, t))
        print(name, "frame", t, "x gap", gap, "speeds", first[0], last[0], u[0], v[0])
        assert abs(kink(u, v) - t) < 4 and gap < 142
        assert (last[0] - first[0]) * (v[0] - u[0]) < 0
        events.append((t, [ids["pale"], ids[name]]))
    pairs = []
    for onset, start, energy in attacks:
        frame = onset * 60000 / 1001
        t, pair = min(events, key=lambda e: abs(frame - e[0]))
        print("onset", onset, "window", start, "energy", energy, "contact", t)
        assert abs(frame-t) < 3
        pairs.append(pair)
    (ws / "answer.json").write_text(json.dumps({"pairs": pairs}) + "\n")


if __name__ == "__main__":
    solve(Path(sys.argv[1]))
