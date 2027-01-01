"""Calibrate each player's angular gain and recover the motion of held-out clips."""

import ctypes
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from pose import FOCAL, motion


def measure(video, match):
    raw = subprocess.check_output(
        [
            "ffmpeg",
            "-v",
            "error",
            "-threads",
            "2",
            "-i",
            str(video),
            "-f",
            "rawvideo",
            "-pix_fmt",
            "gray",
            "-",
        ]
    )
    frames = np.frombuffer(raw, np.uint8).reshape(-1, 430, 860)

    def correspondences(a, b):
        rows = np.zeros((500, 8), np.float32)
        for rx, ry in [(24, 14), (108, 50)]:
            n = match(a.ctypes.data, b.ctypes.data, rows.ctypes.data, rx, ry, len(rows))
            if n < 0:
                raise MemoryError("corner matching failed")
            if (rows[:n, 5] > 0.85).sum() >= 42:
                break
        return rows[:n].astype(float)

    with ThreadPoolExecutor(max_workers=4) as pool:
        pairs = list(pool.map(correspondences, frames[:-1], frames[1:]))
    return motion(pairs, frames)


def calibrate(csv, observed):
    data = np.genfromtxt(csv, delimiter=",", names=True)
    timestamps = data["frame_pts_s"][
        np.searchsorted(data["frame"], np.arange(len(observed) + 1))
    ]
    ticks = data["source_s"]
    positions = np.column_stack((data["x"], data["y"]))

    def fit(lag_ms):
        # Allow phase uncertainty during calibration only.
        ts = timestamps + lag_ms * 0.001
        xy = np.stack([np.interp(ts, ticks, axis) for axis in positions.T], 1)
        xy[0] += min(0, (ts[0] - ticks[0]) / (ticks[1] - ticks[0])) * (
            positions[1] - positions[0]
        )
        delta = np.diff(xy, axis=0)
        factor = np.sum(observed * delta) / np.sum(delta * delta)
        return np.sum((observed - factor * delta) ** 2), factor

    _, fitted = min(fit(ms) for ms in range(-32, 17))
    # Quantize the fitted sensitivity to tenths for the default CS angular gain.
    unit = FOCAL * np.deg2rad(0.022)
    sensitivity = round(float(fitted / unit), 1)
    if sensitivity <= 0:
        raise ValueError("calibration is degenerate")
    return sensitivity * unit


def solve(ws, library):
    match = ctypes.CDLL(str(library)).match
    match.restype = ctypes.c_int
    match.argtypes = [ctypes.c_void_p] * 3 + [ctypes.c_int] * 3
    manifest = json.loads((ws / "manifest.json").read_text(encoding="utf-8-sig"))
    answer = {}
    for pair in manifest["pairs"]:
        ref = pair["calibration"]
        scale = calibrate(ws / (ref + ".csv"), measure(ws / (ref + ".mp4"), match))
        for key in pair["clips"]:
            delta = measure(ws / (key + ".mp4"), match)
            path = np.vstack((np.zeros(2), np.cumsum(delta, axis=0) / scale))
            answer[key] = path[manifest["frames"]].round(6).tolist()
    (ws / "answer.json").write_text(
        json.dumps(answer, allow_nan=False) + "\n", encoding="utf8"
    )


if __name__ == "__main__":
    if len(sys.argv) == 3:
        solve(Path(sys.argv[1]), Path(sys.argv[2]))
    else:
        # Compile outside the read-only solution directory. On Windows the
        # helper process must release the loaded DLL before cleanup.
        with TemporaryDirectory() as tmp:
            library = Path(tmp) / ("track.dll" if os.name == "nt" else "track.so")
            subprocess.run(
                [
                    "gcc",
                    "-O3",
                    "-ffast-math",
                    "-march=native",
                    "-shared",
                    "-fPIC",
                    str(Path(__file__).with_name("track.c")),
                    "-o",
                    str(library),
                    "-lm",
                ],
                check=True,
            )
            subprocess.run(
                [sys.executable, "-B", __file__, sys.argv[1], str(library)], check=True
            )
