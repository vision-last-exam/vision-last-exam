"""Audit the two linked turns in the delivered, single-camera movie."""

import argparse
import hashlib
import itertools
from pathlib import Path
import runpy

import cv2 as cv
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
# Manual readings in the 800 x 492 input, with (0, 0) at top left.
# In order: middle of E's projecting tab, its two corners (A end, C end),
# then the finger joint at the C end of E. All four are approximate.
POINTS = {
    2880: [(279, 245), (274, 229), (274, 260), (314, 285)],
    3030: [(236, 245), (232, 228), (233, 260), (275, 281)],
    3180: [(300, 184), (282, 180), (318, 189), (356, 163)],
}
STILLS = [2880, 3030, 3048, 3064, 3116, 3134, 3138, 3146, 3156, 3164, 3172, 3180]
WINDOWS = (11, 15, 21, 31, 41)


def read():
    movie = ROOT / "environment/assets/input.mp4"
    digest = hashlib.sha256(movie.read_bytes()).hexdigest()
    if digest != "75306158d0df06090a2e217f5481b18eb03f353aa9fb42c4ca5fd6c00a17c713":
        raise ValueError("Use the packaged movie")
    capture = cv.VideoCapture(str(movie))
    capture.set(cv.CAP_PROP_POS_FRAMES, 2880)
    frames, stills = {}, {}
    for n in range(2880, 3181):
        ok, frame = capture.read()
        if not ok:
            raise ValueError(f"Cannot read frame {n}")
        if n in STILLS:
            stills[n] = frame[80:320, 165:425].copy()
        frames[n] = cv.cvtColor(frame, cv.COLOR_BGR2GRAY)
    capture.release()
    return frames, stills


def sheet(stills, path):
    """Place unaltered 260 x 240 crops above a strip with frame numbers."""
    cells = []
    for n in STILLS:
        strip = np.full((28, 260, 3), 24, np.uint8)
        cv.putText(strip, f"Frame {n}", (10, 20), cv.FONT_HERSHEY_SIMPLEX,
                   0.53, (240, 240, 240), 1, cv.LINE_AA)
        cells.append(np.vstack([stills[n], strip]))
    result = np.vstack([np.hstack(cells[j:j + 4]) for j in range(0, 12, 4)])
    if not cv.imwrite(str(path), result, [cv.IMWRITE_JPEG_QUALITY, 95]):
        raise OSError(path)


def flow(frames, start, stop, window):
    # Nominal coordinates, then a sensitivity check of eight nearby seeds.
    offsets = [(0, 0)] + [p for p in itertools.product((-2, 0, 2), repeat=2)
                          if p != (0, 0)]
    points = np.float32(POINTS[start])[:, None] + np.float32(offsets)
    points = points.reshape(-1, 2)
    live = np.ones(len(points), dtype=bool)
    step = 1 if stop > start else -1
    for n in range(start, stop, step):
        points, status, _ = cv.calcOpticalFlowPyrLK(
            frames[n], frames[n + step], points, None, winSize=(window, window),
            maxLevel=3, criteria=(cv.TERM_CRITERIA_EPS | cv.TERM_CRITERIA_COUNT, 30, 0.01),
        )
        live &= status.ravel().astype(bool)
        points[~live] = 0
    points[~live] = np.nan
    delta = points.reshape(4, 9, 2) - np.float32(POINTS[stop])[:, None]
    return np.linalg.norm(delta, axis=2)


def report(frames):
    print("OpenCV", cv.__version__)
    print("Endpoint errors in pixels. Columns are in POINTS order. A dash means lost.")
    for start, stop in [(2880, 3030), (3030, 2880), (3030, 3180), (3180, 3030)]:
        print(f"Frames {start} to {stop}")
        errors = []
        for size in WINDOWS:
            e = flow(frames, start, stop, size)
            errors.append(e)
            print(size, *("-" if np.isnan(v) else f"{v:.1f}" for v in e[:, 0]))
        for label, data in [("Tab centre", np.array(errors)[:, 0, :]),
                            ("All four", np.array(errors))]:
            live = data[np.isfinite(data)]
            print(label, "valid", live.size, "of", data.size,
                  "median valid error", round(float(np.median(live)), 1),
                  "within 5/10/20 px", *(int((live <= r).sum()) for r in [5, 10, 20]))


def audit_poses():
    ref = runpy.run_path(str(ROOT / "solution/solve.py"))
    rotate = ref["rotate"]
    # The two openings are labelled by what they will receive.
    before = dict(U="A", S="E", D="C", N="B", W="base", E="lid")
    intermediate = rotate(before, "USDN")
    after = intermediate
    for pair in ("UD", "SW", "NE"):
        after = rotate(after, pair)
    assert after == rotate(rotate(before, "SUW"), "DEN")
    assert after["S"] == "base" and after["N"] == "lid"
    order = "".join(after[s] for s in "UEDW")
    print("Top, near, bottom, far before and between turns",
          *("".join(p[s] for s in "USDN") for p in [before, intermediate]))
    print("Opening from top clockwise, then final answer under each phase")
    for k in range(4):
        phase = order[k:] + order[:k]
        # Feed the hypothesized opening to the same downstream turn replay.
        top, right, bottom, left = phase
        labels = left + bottom + right + top + "D"
        print(phase, ref["reconstruct"](labels))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--sheet", type=Path, help="Optional output JPEG")
    args = parser.parse_args()
    cv.setNumThreads(1)
    frames, stills = read()
    if args.sheet:
        sheet(stills, args.sheet)
    audit_poses()
    report(frames)
