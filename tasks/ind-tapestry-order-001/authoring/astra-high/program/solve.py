"""Reconstruct the sloping teal patch using marked spans, thread pitch and handoff evidence.

Usage: python solve.py                # diagnostics only
       python solve.py --submit       # create answer.json once
Requires the MP4s and WebPs in the current directory, NumPy, and OpenCV.
"""
from pathlib import Path
import csv
import json
import sys

import cv2 as cv
import numpy as np

# Manual readings: index, direction of working weft, estimated left/right x
# and y of a horizontal sample through the vertical warps. These are in
# the patch-centered crop returned by locate(), not full camera coordinates.
# The left and right delimit the horizontal reach of the current pass.
# For T and R the right turn is more visible than the returning thread.
# Three partial transfers have no independent span measurement.
marks = {
    "A": (1, "L", 143, 215, 66),
    "B": (3, "R", 136, 190, 76),
    "C": (3, "R", 144, 225, 56),
    "D": (2, "L", 138, 202, 74),
    "E": (2, "L", 146, 213, 74),
    "F": (7, "R", 134, 194, 61),
    "G": (5, "R", 141, 194, 72),
    "H": (2, "L", 148, 193, 69),
    "K": (3, "L", 133, 222, 40),
    "L": (3, "L", 141, 230, 60),
    "N": (3, "R", 142, 231, 49),
    "P": (4, "R", 146, 249, 64),
    "R": (0, "L", 136, 235, 100),
    "S": (5, "R", 137, 224, 64),
    "T": (0, "L", 136, 245, 110),
    "U": (1, "L", 139, 196, 67),
    "V": (2, "L", 146, 221, 64),
    "W": (4, "R", 142, 215, 60),
    "X": (4, "R", 139, 211, 78),
}
# Appearance of the old loop, from inspection across the MP4 and final WebP.
# The named groups independently separate similar spans.
fringe = {
    "initial round loop": "LNPRST",
    "loop shifts down at orange": "CKMQVX",
    "low right over ties": "AW",
    "higher right": "BDEF",
    "tilted white bobbin and changing loop": "GHJU",
}

def views(k):
    cap = cv.VideoCapture(k+".mp4")
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        yield frame[300:840, 780:1480]
    cap.release()
    last = cv.resize(cv.imread(k+".webp"), (1000, 540))
    yield cv.copyMakeBorder(last[:, :560], 0, 0, 140, 0, cv.BORDER_CONSTANT)

def locate(img):
    b, g, r = cv.split(cv.blur(img, (5, 5)).astype(float))
    mask = ((g-r > 5) & (b-r > 2) & (g > 45) & (b < 140)).astype(np.uint8)
    stats = cv.connectedComponentsWithStats(mask)[2]
    good = [s for s in stats[1:] if s[0] < 455 and 80 < s[1] < 390
            and s[2] > 25 and s[3] > 12 and s[4] > 560]
    if good:
        x, y, _, h, _ = max(good, key=lambda s: s[4])
        y += h
    else:
        x, y = 310, 245
    x, y = int(np.clip(x, 140, 466)), int(np.clip(y, 160, 350))
    return img[y-160:y+190, x-140:x+230], x-140, y-160

def pitch(roi, x1, x2, y):
    gray = cv.cvtColor(roi, cv.COLOR_BGR2GRAY).astype(float)
    u = gray[y-6:y+7, x1:x2].mean(axis=0)
    f = np.linspace(.13, .24, 1200)
    ft = np.exp(2j*np.pi*np.outer(f, np.arange(len(u))))
    strength = np.abs((ft*(u-u.mean())).mean(axis=1))
    i = strength.argmax()
    return 1/f[i], strength[i]

def scaled_height(roi):
    # An independent, coarse check, noisy when cloth or ties are occluded.
    _, g, r = roi[:, 156:191].astype(float).transpose(2, 0, 1)
    chroma = (g-r).mean(1)
    def crossing(channel, lo, hi):
        ii = np.flatnonzero(channel[lo:hi] > 0)
        if not len(ii):
            raise ValueError
        i = lo + ii[0]
        a, b = channel[i-1:i+1]
        if a == b:
            raise ValueError
        return i - 1 + a/(a-b)
    upper = crossing(chroma, 84, 144)
    base = crossing(-chroma, max(140, int(upper+18)), 180)
    q = np.convolve(g.mean(1), [.5, 1, .5], 'same')
    q -= np.convolve(q, np.ones(17)/17, 'same')
    ties = [i-base for i in range(int(base+45), int(base+170))
            if q[i] > 30 and q[i] == q[i-7:i+8].max()]
    if len(ties) < 3:
        raise ValueError
    scale = np.mean([p/(1+j*.36) for j,p in enumerate(ties[:3])])
    if not 57 < scale < 84:
        raise ValueError
    return (base-upper)/scale

def solve():
    ids = sorted(p.stem for p in Path(".").glob("?.mp4"))
    assert set(ids) == set(marks) | set("JMQ")
    group = {k: name for name, members in fringe.items() for k in members}
    span, rows, panels = {}, {}, {}
    for k in ids:
        seq = [locate(a) for a in views(k)]
        heights = []
        for roi, _, _ in seq:
            try:
                heights.append(scaled_height(roi))
            except ValueError:
                continue
        row = [k, group[k], round(float(np.median(heights)), 3), len(heights)]
        if k in marks:
            i, way, x1, x2, y = marks[k]
            a, dx, dy = seq[i]
            d, amp = pitch(a, x1, x2, y)
            span[k] = (x2-x1)/d
            row += [i, way, x1+dx+780, x2+dx+780, y+dy+300,
                    round(float(d), 3), round(float(amp), 2), round(float(span[k]), 2)]
            title = f"{k}{i} {way} {span[k]:.2f}"
            a = a.copy()
            cv.line(a, (x1,y-6), (x2,y-6), (0,210,255), 1)
            for x in (x1,x2):
                cv.line(a, (x,y-12), (x,y+6), (0,210,255), 1)
        else:
            row += [""]*8
            a = seq[0][0].copy()
            title = k+"0 transfer"
        rows[k] = row
        cv.putText(a, title, (3,20), 0, .54, (0,0,0), 4)
        cv.putText(a, title, (3,20), 0, .54, (255,255,255), 1)
        panels[k] = a[:295,:332]
    # The nineteen observed broad sweeps alternate. The widest one returns
    # to the left. Separate the two directions so the same reach can recur.
    runs = {d: sorted((k for k in marks if marks[k][1] == d),
                     key=span.get, reverse=True) for d in "LR"}
    order = []
    for i in range(len(runs["L"])):
        for d in "LR":
            if i < len(runs[d]):
                order.append(runs[d][i])
    # M continues the K beat and parks the scraper. Q manipulates the lifted
    # strand at the left with the scraper parked, then C crosses to the right.
    # J parks the scraper being placed at the end of U, before G takes it.
    for before, after, extra in [("K","C","MQ"), ("U","G","J")]:
        i = order.index(before)+1
        assert order[i] == after
        order[i:i] = list(extra)
    assert sorted(order) == ids and order.index("X") == 11
    assert [group[k] for k in order] == sorted(
        (group[k] for k in order), key=list(fringe).index)
    cols = ["id","loop_group","median_relative_height","height_samples","frame",
            "direction","full_x1","full_x2","full_y","pitch_px","amplitude","span_pitches"]
    with open("measurements.csv","w",encoding="utf-8",newline="") as fp:
        w = csv.writer(fp)
        w.writerow(cols)
        w.writerows(rows[k] for k in order)
    images = [panels[k] for k in order] + [np.zeros_like(panels["X"])]*2
    cv.imwrite("measurements.jpg", np.vstack([np.hstack(images[i:i+4])
               for i in range(0,len(images),4)]))
    print("Full sequence:", " ".join(order))
    print("Measured passes:", len(span), " Partial transfers:", len(ids)-len(span))
    result = {"order": [k for k in order if k != "X"]}
    payload = (json.dumps(result, separators=(",",":")) + "\n").encode("utf-8")
    assert len(payload) <= 65536 and len(result["order"]) == 21
    if "--submit" in sys.argv:
        with open("answer.json","xb") as out:
            out.write(payload)
        assert Path("answer.json").read_bytes() == payload
        print("Wrote", len(payload), "bytes")

if __name__ == "__main__":
    solve()
