"""Scene-specific reconstruction. Pixel landmarks are visual observations.
See authoring/observations.md for the decisions at occlusions.
"""
import json
import os
from pathlib import Path

import cv2 as cv
import numpy as np
from scipy.io.wavfile import read
from scipy.optimize import linear_sum_assignment

cv.setNumThreads(1)

# Each sequence gives consecutive x coordinates through the visible
# body (X_low is on the way out). Measure y independently within fixed
# vertical limits. Allow neutral pixels for the very small blurred dice.
STRIPS = {
    "D": (40, [166,186,213,231,248,262,277,293,306,319,331,343,353,364],345,490,-5),
    "A": (26, [310,335,354,376,393,410,415,421,427,431,436],376,624,0),
    "E": (49, [388,403,415,428,441,455,464,478,490,502,513,524,535],360,490,-5),
    "X_low": (46, [490,502,516,528,537,545,553,561,570],507,710,0),
}


def tracks(frames):
    # For the projected overlap only, follow the streak across the
    # front of B visually, using its approximate y in each frame.
    pts = {"X_turn": (38,[532,529,524,519,519,518,523,539,553,574,588]),
           "B": right_edge(frames)}
    for key,(first,xs,lo,hi,margin) in STRIPS.items():
        ys = []
        for i,x in enumerate(xs,first):
            b,_,r = cv.split(frames[i][lo:hi,x-12:x+13].astype(np.int16))
            row = np.where((r < 80) & (b-r > margin))[0]
            assert len(row) > 0
            ys.append(round(np.median(row)+lo))
        pts[key] = first,ys
    return pts


# Reviewed in-frame continuations, indexed by original decoded frame number.
# No extrapolation across the frame boundary for X.
PATHS = {
    "A": [(31,410,540),(40,453,360),(53,520,136),(62,477,191),(70,446,239),
          (87,413,306),(110,400,381),(140,460,437),(190,501,443)],
    "B": [(39,426,528),(45,478,468),(51,530,380),(62,589,265),(71,620,248),
          (87,615,324),(110,608,354),(140,621,359),(190,661,371)],
    "D": [(47,293,457),(54,373,355),(60,444,267),(66,521,188),(70,564,148),
          (80,564,239),(88,552,305),(99,509,314),(122,461,327),(190,453,330)],
    "E": [(49,391,431),(56,478,444),(64,556,364),(70,623,314),(76,686,277),
          (83,730,281),(94,740,297),(122,732,298),(190,730,302)],
}
# Candidate upward faces in last frame (x,y,w,h,minimum component area).
TOPS = [(714,288,27,22,9),(636,332,42,52,85),
        (440,319,28,21,34),(464,410,62,54,85)]


def bursts(wav, threshold=3000):
    rate, pcm = read(wav)
    samples = np.flatnonzero(np.abs(pcm[:2*rate].astype(np.int32)) >= threshold)
    groups = np.split(samples, np.where(np.diff(samples) > rate * .04)[0]+1)
    assert len(groups) == 6
    return np.array([g[0] * 30 / rate for g in groups])


def movie(path):
    cap = cv.VideoCapture(str(path), cv.CAP_FFMPEG, [cv.CAP_PROP_N_THREADS,1])
    frames = {}
    for i in range(288):
        ok, frame = cap.read()
        assert ok
        if i < 65 or i == 287 or any(i == j for p in PATHS.values() for j,_,_ in p):
            frames[i] = frame
    cap.release()
    return frames


def right_edge(frames, margin=5):
    edge = []
    for i in range(33,45):
        # Follow the leading boundary of the large merged silhouette.
        # Reject isolated shadow pixels and A to the upper right.
        b,g,r = cv.split(frames[i][476:566,300:390+19*(i-33)].astype(np.int16))
        mask = (r < 50) & (g < 50) & (b-r > margin)
        _, labels, stats, _ = cv.connectedComponentsWithStats(mask.astype(np.uint8))
        _, x = np.where(labels == 1 + stats[1:,4].argmax())
        edge.append(round(np.percentile(x + 300,99)))
    return 33, edge


def change(start, values):
    # Two straight segments meet at t. The design matrix columns represent
    # intercept, speed and speed change. No sound used to choose t.
    x = start + np.arange(len(values))
    best = (np.inf, None)
    for t in np.arange(x[2], x[-2]+.01, .05):
        basis = np.column_stack([np.ones(len(x)),x,np.maximum(x-t,0)])
        v = np.linalg.lstsq(basis, values, rcond=None)[0]
        residual = np.linalg.norm(values - basis @ v)
        best = min(best, (residual,t))
    return best[1]


def dots(frame, threshold=80):
    counts = []
    for x,y,w,h,area in TOPS:
        gray = cv.cvtColor(frame[y:y+h,x:x+w], cv.COLOR_BGR2GRAY)
        _,_,stats,centers = cv.connectedComponentsWithStats((gray>threshold).astype(np.uint8))
        # Keep the interior of each face. Bright foil reaches into corners.
        counts.append(sum(1 for (_,_,_,_,k),(u,v) in zip(stats[1:],centers[1:])
                          if k >= area and ((u-w/2)**2+(v-h/2)**2 < (0.46*w)**2)))
    return counts


def recover(root):
    onsets = bursts(root/"throw.wav")
    frames = movie(root/"throw.mp4")
    for path in PATHS.values():
        for i,x,y in path:
            b,g,r = cv.split(frames[i][y-15:y+16,x-15:x+16].astype(np.int16))
            assert np.sum((b-r>0) & (r<100)) > 10, (i,x,y)
    pts = tracks(frames)
    breaks = np.array([change(*track) for track in pts.values()])
    rows, cols = linear_sum_assignment((breaks[:,None]-onsets)**2)
    slot = dict(zip(pts,cols))
    assert np.max(abs(breaks[rows]-onsets[cols])) < 2
    endpoints = np.array([path[-1][1:] for path in PATHS.values()])
    final = np.array([[x+w/2,y+h/2] for x,y,w,h,_ in TOPS])
    distances = np.linalg.norm(endpoints[:,None]-final,axis=2)
    ids, faces = linear_sum_assignment(distances)
    assert max(distances[ids,faces]) < 32
    labels = dots(frames[287])
    print("bursts",onsets, "breaks",dict(zip(pts,breaks)))
    print("terminal pips",labels, "distance from tracked endpoints",distances[ids,faces])
    out = [0] * len(onsets)
    for key,face in zip(PATHS,faces):
        out[slot[key]] = labels[face]
    return {"clacks": out}


if __name__ == "__main__":
    workspace = Path(os.environ.get("VLE_WORKSPACE_DIR","/workspace"))
    (workspace/"answer.json").write_text(json.dumps(recover(workspace)) + "\n")
