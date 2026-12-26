"""Reviewer-only signal checks. Never placed in the solver's image."""
import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
import subprocess
import zipfile

import numpy as np


def video(path, filters, width, height):
    raw = subprocess.check_output([
        "ffmpeg", "-v", "error", "-i", str(path), "-an", "-vf", filters,
        "-fps_mode", "passthrough", "-enc_time_base", "1:90000",
        "-pix_fmt", "rgb24", "-f", "rawvideo", "-",
    ])
    return np.frombuffer(raw, "uint8").reshape(-1, height, width, 3)


def paper(path):
    # Keep every presentation timestamp, including irregular camera intervals.
    pts = subprocess.check_output([
        "ffprobe", "-v", "error", "-select_streams", "v:0", "-show_frames",
        "-show_entries", "frame=best_effort_timestamp_time", "-of", "json", str(path),
    ])
    times = np.array([float(f["best_effort_timestamp_time"])
                      for f in json.loads(pts)["frames"]])
    # Reduce the same spatial patch to one RGB triplet per frame.
    rgb = video(path, "crop=576:360:256:180,scale=1:1:flags=area", 1, 1)[:, 0, 0]
    assert len(times) == len(rgb) == 1078

    def onsets(mask):
        return times[np.flatnonzero(mask & ~np.r_[False, mask[:-1]])]

    white = onsets(rgb.min(axis=1) > 235)
    red = onsets((rgb[:, 0] > 180) & (rgb[:, 1] < 25) & (rgb[:, 2] < 45))
    assert len(white) == 10 and len(red) == 2
    assert white[3] < red[0] < red[1] < white[4]
    assert abs((white[-1] - white[0]) - 6.96) < 0.05
    print("White flash onsets (s)", white)
    print("Red flash onsets (s)", red)
    print("White onset span (s)", white[-1] - white[0])


def match(query, reference):
    """Mean channel-wise correlation at each possible start time."""
    n = len(query)
    x = query - query.mean(axis=0)
    channels = []
    for a, b in zip(x.T, reference.T):
        sums = np.cumsum(np.r_[0, b])
        squares = np.cumsum(np.r_[0, b * b])
        power = squares[n:] - squares[:-n] - (sums[n:] - sums[:-n]) ** 2 / n
        dot = np.convolve(b, a[::-1], "valid")
        channels.append(dot / np.sqrt((a @ a) * np.maximum(1, power)))
    return np.mean(channels, axis=0)


def egg(path, library):
    rgb = video(path, "fps=12,crop=60:70:312:190,scale=1:1:flags=area", 1, 1)
    x = rgb[:, 0, 0].astype(float)
    assert len(x) == 180
    results = []
    windows = 0
    prefix = "egg-original-1000/"
    with zipfile.ZipFile(library) as z:
        catalog = z.read(prefix + "catalog.csv").decode("utf-8-sig")
        for row in csv.DictReader(io.StringIO(catalog)):
            raw = z.read(prefix + "sig/" + row["video_id"] + ".npy")
            if hashlib.sha256(raw).hexdigest() != row["npy_sha256"]:
                raise ValueError("signature hash mismatch")
            y = np.load(io.BytesIO(raw), allow_pickle=False).mean(axis=(1, 2))
            scores = 0.6 * match(x, y) + 0.4 * match(x[2:] - x[:-2], y[2:] - y[:-2])
            windows += len(scores)
            idx = int(np.argmax(scores))
            results.append((float(scores[idx]), row["video_id"], idx / 12, row["title"]))
    print(len(results), "trailers,", windows, "windows")
    assert len(results) == 1000 and windows == 1279367
    assert max(results)[1:3] == ("OeLj7vehNNrq", 1.25)
    for line in sorted(results, reverse=True)[:2]:
        print(line)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("inputs", type=Path)
    parser.add_argument("library", nargs="?", type=Path)
    args = parser.parse_args()
    paper(args.inputs / "01.mp4")
    if args.library:
        egg(args.inputs / "02.mp4", args.library)
