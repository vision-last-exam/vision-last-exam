"""Track rocking patches in the supplied movie, with no reference annotations."""

import json
import math
from pathlib import Path
import sys

import cv2
import numpy as np
from scipy.ndimage import uniform_filter1d


LENGTH, QUERY = 600, 300


def read_clip(cap):
    # Only spatial subsampling. A two-frame time shift must still be 1/30 s.
    frames = np.empty((LENGTH, 360, 640), dtype=np.uint8)
    for i in range(LENGTH):
        ok, image = cap.read()
        if not ok or image.shape[:2] != (720, 1280):
            raise ValueError("incomplete or resized movie")
        small = cv2.resize(image, (640, 360), interpolation=cv2.INTER_AREA)
        frames[i] = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
    return frames


def reversals(frames):
    # A strong swing in one direction followed two samples later by the
    # reverse swing. Accumulating products (rather than changes in mean
    # brightness) lets the two sides of an abdomen contribute together.
    d = frames[2:].astype(np.float32) - frames[:-2]
    opposite = -d[2:] * d[:-2]
    energy = (d[2:]**2 + d[:-2]**2) * .5
    return opposite, energy  # index 0 is centered at input frame 2


def candidates(clip):
    maps = reversals(clip[QUERY-17:QUERY+18])
    c, p = (cv2.GaussianBlur(m.mean(0), (0, 0), 4.5) for m in maps)
    # Downweight strong but aperiodic traffic. Look everywhere on the comb;
    # neither the number of dancers nor their positions are known.
    strength = c - .45*p
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (31, 31))
    peaks = (strength == cv2.dilate(strength, kernel)) & (strength > 12) & (c > .5*p)
    y, x = np.nonzero(peaks)
    return zip(x, y)


def follow(clip, x, y):
    # Keep a generous box about the query point. Bin products on a 4-pixel
    # grid *after* computing them at camera rate, then integrate for 13 frames.
    x0, y0 = max(0, x-64), max(0, y-64)
    area = clip[:, y0:y+64, x0:x+64]
    h, w = (v//2*2 for v in area.shape[1:])

    def pool(m):
        small = cv2.resize(m.reshape(-1, w), (w//2, len(m)*h//2),
                           interpolation=cv2.INTER_AREA)
        return uniform_filter1d(small.reshape(-1, h//2, w//2), 13, axis=0)

    corr, power = map(pool, reversals(area[:, :h, :w]))
    yy, xx = np.mgrid[:h//2, :w//2]
    xx, yy = xx*4 + 2*x0 + 1.5, yy*4 + 2*y0 + 1.5  # full-size pixel centers

    def branch(direction):
        cx, cy = x*2 + .5, y*2 + .5
        track = []
        gain = best = 0.0
        end = 0
        for t in range(QUERY, LENGTH-2 if direction > 0 else 1, 3*direction):
            i = round((cx-2*x0-1.5)/4)
            j = round((cy-2*y0-1.5)/4)
            roi = np.s_[max(j-6, 0):j+7, max(i-6, 0):i+7]
            u, v = xx[roi], yy[roi]
            c, p = corr[t-2][roi], power[t-2][roi]
            # Mean shift with a soft displacement prior for this dancer.
            near = np.exp(-((u-cx)**2 + (v-cy)**2)/(2*11**2))
            weights = near * np.maximum(c-.23*p, 0)
            mass = weights.sum()
            if mass > near.sum():
                cx, cy = (weights*u).sum()/mass, (weights*v).sum()/mass
            support = np.exp(-((u-cx)**2 + (v-cy)**2)/(2*8.5**2))
            coherence = (support*c).sum() / (support*(p+15)).sum()
            track.append((t, cx, cy))
            # Best contiguous evidence from the query. Brief weak swings are
            # OK, but stop before jumping to a return loop or another run.
            gain += coherence - .40
            if gain > best:
                best, end = gain, len(track)
            if best-gain > 1.25:
                break
        return track[:end]

    return np.array(branch(-1)[:0:-1] + branch(1))


def solve_clip(clip):
    runs = []
    for x, y in candidates(clip):
        path = follow(clip, x, y)
        if len(path) < 9:  # transient flicker, not a sustained run
            continue
        # Average several swings at each end to suppress lateral excursions.
        k = min(6, len(path)//4)
        start = path[:k, 1:].mean(0)
        finish = path[-k:, 1:].mean(0)
        cx, cy = (start+finish)/2
        dx, dy = finish-start
        # The sliding window centers are three frames apart.
        runs.append([int(path[0, 0])-1, int(path[-1, 0])+1, round(cx), round(cy),
                     round(math.degrees(math.atan2(dy, dx))) % 360])
    return runs


def main(workspace):
    cv2.setNumThreads(1)
    cap = cv2.VideoCapture(str(workspace/"comb.mp4"), cv2.CAP_FFMPEG,
                           [cv2.CAP_PROP_N_THREADS, 4])
    try:
        answer = {name: solve_clip(read_clip(cap)) for name in "ABCDEFG"}
    finally:
        cap.release()
    (workspace/"answer.json").write_text(json.dumps(answer) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
