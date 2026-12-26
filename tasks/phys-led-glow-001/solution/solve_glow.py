"""Find the first visible scattered glow. Usage: python solve_glow.py input.mp4 glow.json"""

from pathlib import Path
import argparse
import json
import cv2
import numpy as np


def traces(path):
    cap = cv2.VideoCapture(str(path))
    samples = []
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        h, w = frame.shape[:2]

        def patch(x0, y0, x1, y1):
            return frame[
                round(y0 * h) : round(y1 * h), round(x0 * w) : round(x1 * w), :2
            ].mean((0, 1))

        # Blue and green carry the scattered signal. The lower-left reference
        # tracks unrelated blue light traveling across the rest of the arc.
        crown = patch(0.375, 0.1875, 0.469, 0.292)
        reference = patch(0.1875, 0.3125, 0.302, 0.479)
        samples.append([crown, reference])
    cap.release()
    if not samples:
        raise ValueError("No frames decoded")
    return np.stack(samples).transpose(1, 2, 0)


def onsets(signal, fraction):
    # The baseline occupies more than half of this clip. Estimate an
    # illuminated level without relying on the maximum or knowing the count.
    low, high = np.percentile(signal, [50, 90])
    active = signal > low + fraction * (high - low)
    return (np.flatnonzero(active & ~np.r_[False, active[:-1]]) + 1).tolist()


def solve(path):
    crown, reference = traces(path)
    # Start with equal spatial assumptions for the two channels. Refine
    # the blue background coefficient on the dim subset by least squares.
    blue, side = crown[0], reference[0]
    weight = 0.65
    for _ in range(3):
        signal = blue - weight * side
        low, high = np.percentile(signal, [50, 90])
        dim = signal < low + 0.25 * (high - low)
        if dim.sum() > 2 and np.std(side[dim]) > 1:
            weight = np.polyfit(side[dim], blue[dim], 1)[0]
    result = onsets(blue - weight * side, 0.25)
    print("Estimated blue reference weight:", round(float(weight), 3))
    print("First frames:", result)
    for channel, coefficient in [(0, weight), (0, 0.65), (1, 0.65)]:
        signal = crown[channel] - coefficient * reference[channel]
        for level in (0.20, 0.25, 0.30, 0.50):
            trial = onsets(signal, level)
            print(
                "Channel %s, weight %.3f, threshold %.0f%%"
                % ("BG"[channel], coefficient, 100 * level),
                "matched"
                if trial == result
                else f"removed {sorted(set(result) - set(trial))}, added {sorted(set(trial) - set(result))}",
            )
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.write_text(json.dumps({"onsets": solve(args.input)}) + "\n")
