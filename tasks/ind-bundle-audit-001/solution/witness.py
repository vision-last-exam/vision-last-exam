"""Measure the ordering of four ends in each of two sweeps of one group."""
from itertools import product
import cv2 as cv
import numpy as np


def frames(video):
    kept = {}
    for index in (427, 480):
        video.set(cv.CAP_PROP_POS_FRAMES, index)
        ok, frame = video.read()
        assert ok
        kept[index] = frame
    return kept


def ends(kept, shift=0, radius=1, cutoff=145):
    # The oblique rail crosses near the far end of the row without
    # touching it. Use separate rows of rays for the opposite ends.
    data = [(427, [39, 56, 69, 78], 0, 60),
            (480, [69, 89, 115, 127], 40, 160)]
    edges = []
    for index, xs, top, bottom in data:
        frame = kept[index]
        points = []
        for x in xs:
            x += shift
            band = frame[top:bottom, x-radius:x+radius+1, 1].mean(axis=1)
            rising = np.flatnonzero(band > cutoff)
            if not rising.size:
                return None
            points.append(top + int(rising[0 if top == 0 else -1]))
        edges.append(points)
    return edges


if __name__ == '__main__':
    import sys
    cv.setNumThreads(1)
    v = cv.VideoCapture(sys.argv[1],cv.CAP_FFMPEG,[cv.CAP_PROP_N_THREADS,1])
    v = frames(v)
    print(ends(v))
    stats = []
    for shift, radius, cutoff in product(range(-2,3), (1,2,3), range(120,181,10)):
        pair = ends(v, shift, radius, cutoff)
        if pair is None:
            print("missing",shift,radius,cutoff)
            continue
        far, near = pair
        stats.append((max(far[:3])-min(far[:3]),far[3]-max(far[:3]),
                      abs(near[1]-near[0]),min(near[:2])-max(near[2:])))
    print(len(stats),np.min(stats,axis=0),np.max(stats,axis=0))
