"""Reproduce the task media from two source videos. No downloads."""

import argparse
import hashlib
import subprocess
from pathlib import Path

import cv2
import numpy as np

# Exclusive source endpoints in seconds, with integer 60 Hz sample stride.
START = 3060
CUTS = [
    (125, 6),
    (163.6, 1),
    (166, 2),
    (175, 6),
    (187, 2),
    (198, 3),
    (308, 18),
    (315, 4),
    (360, 16),
    (366, 4),
    (437, 16),
    (443, 2),
    (447, 6),
    (450, 2),
    (454, 6),
    (460.5, 2),
]
MASKS = [(197, 202), (236, 242), (263.5, 269), (394.5, 400), (435, 438)]
HASHES = ["852f661e86e343e9f0d65617382a3468", "0f594fe9cebc2e45f454aa9bc65b7aff"]
HOLD = 36
TAGS = dict(zip([60 * t for t in (60, 72, 83, 100, 118)], "ABCED"))


def source(folder, camera):
    path = folder / f"03_noglove_cam{camera}_720.mp4"
    with path.open("rb") as file:
        digest = hashlib.md5(usedforsecurity=False)
        for chunk in iter(lambda: file.read(1 << 20), b""):
            digest.update(chunk)
    if digest.hexdigest() != HASHES[camera - 1]:
        raise ValueError(f"Source checksum differs for {path.name}")
    stream = cv2.VideoCapture(str(path))
    assert stream.isOpened() and stream.get(cv2.CAP_PROP_FPS) == 60
    return stream


def sample(frame, index):
    if index < 9816:
        crop = frame[285:585, 480:1056].copy()
        crop[:39] = (22, 20, 18)
        return cv2.copyMakeBorder(
            cv2.resize(crop, (800, 416), interpolation=cv2.INTER_CUBIC),
            38,
            38,
            0,
            0,
            cv2.BORDER_CONSTANT,
            value=(22, 20, 18),
        )
    crop = frame[300:546, 496:896].copy()
    if any(a * 60 <= index < b * 60 for a, b in MASKS):
        crop[:90] = (22, 20, 18)
    return cv2.resize(crop, (800, 492), interpolation=cv2.INTER_CUBIC)


def label(frame, name):
    cv2.putText(
        frame,
        "PIECE   " + name,
        (319, 30),
        cv2.FONT_HERSHEY_DUPLEX,
        1.0,
        (40, 219, 251),
        2,
        cv2.LINE_AA,
    )
    return frame


def build(folder, out):
    video = source(folder, 1)
    video.set(cv2.CAP_PROP_POS_FRAMES, START)
    process = subprocess.Popen(
        [
            "ffmpeg",
            "-hide_banner",
            "-loglevel",
            "error",
            "-y",
            "-f",
            "rawvideo",
            "-s",
            "800x492",
            "-pix_fmt",
            "bgr24",
            "-framerate",
            "30",
            "-i",
            "-",
            "-map_metadata",
            "-1",
            "-an",
            "-c:v",
            "libx264",
            "-preset",
            "medium",
            "-crf",
            "21",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            str(out / "input.mp4"),
        ],
        stdin=subprocess.PIPE,
    )
    begin, count = START, 0
    with process.stdin as sink:
        for stop, step in CUTS:
            print(f"Source {begin / 60:.2f} s -> frame {count}", flush=True)
            for index in range(begin, int(stop * 60)):
                if (index - begin) % step:
                    assert video.grab()
                    continue
                ok, frame = video.read()
                assert ok
                selected = sample(frame, index)
                if index in TAGS:
                    print("Piece", TAGS[index], "at", count)
                    poster = label(selected.copy(), TAGS[index]).tobytes()
                    count += HOLD
                    for _ in range(HOLD):
                        sink.write(poster)
                sink.write(selected.tobytes())
                count += 1
            begin = int(stop * 60)
    if process.wait():
        raise RuntimeError("Encoding failed")
    video.release()
    print(f"{count} frames at 30 fps")


# Source seconds on the two independent camera clocks. Use the surrounding
# frames for rapid motions. The times do not imply sub-frame synchronization.
SHEETS = {
    "stack": [
        60,
        66.9,
        72,
        76.8,
        83,
        91.6,
        100,
        106.6,
        118,
        126.3,
        127.7,
        128.8,
        129.4,
        130.5,
    ],
    "joins": [
        137.9,
        139.8,
        143.6,
        145,
        150.2,
        150.35,
        150.6,
        152.3,
        152.6,
        153.4,
        154.25,
        154.6,
        155.5,
        161.6,
        161.95,
        162.05,
        162.3,
        162.5,
    ],
    "assembly": [
        163.6,
        164.4,
        165.5,
        175.0,
        176.8,
        179.3,
        182.5,
        183.2,
        185.3,
        190.5,
        194.1,
        196.8,
        215.6,
        280.6,
    ],
    "teardown": [
        364.2,
        370.5,
        403.0,
        430.0,
        438.5,
        438.95,
        441.2,
        444.6,
        448.7,
        449.0,
        449.4,
        451.6,
        455.8,
        457.2,
        457.5,
        457.9,
    ],
}


def evidence(folder, out):
    streams = [source(folder, i) for i in (1, 2)]
    for name, times in SHEETS.items():
        rows = []
        for t in times:
            pair = []
            for camera, video in enumerate(streams, 1):
                k = round(t * 60)
                video.set(cv2.CAP_PROP_POS_FRAMES, k)
                ok, frame = video.read()
                if not ok:
                    raise RuntimeError(f"Cannot read frame {k}")
                if name == "stack":
                    crop = (
                        frame[325:535, 535:1005]
                        if camera == 1
                        else frame[390:600, 510:980]
                    )
                elif name == "joins" and camera == 1:
                    crop = frame[314:524, 581:941]
                elif camera == 1:
                    crop = frame[300:510, 500:860]
                else:
                    crop = frame[390:600, 496:856]
                tile = cv2.copyMakeBorder(
                    crop, 26, 0, 0, 0, cv2.BORDER_CONSTANT, value=(34, 31, 27)
                )
                cv2.putText(
                    tile,
                    f"Camera {camera}    {t:.2f} s     #{k}",
                    (10, 18),
                    cv2.FONT_HERSHEY_DUPLEX,
                    0.49,
                    (251, 235, 201),
                    1,
                    cv2.LINE_AA,
                )
                pair.append(tile)
            rows.append(np.hstack(pair))
        ok = cv2.imwrite(
            str(out / f"{name}.jpg"), np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 90]
        )
        if not ok:
            raise RuntimeError("Cannot save evidence")
    for stream in streams:
        stream.release()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source_dir", type=Path)
    parser.add_argument("output_dir", type=Path)
    args = parser.parse_args()
    args.output_dir.mkdir(exist_ok=True, parents=True)
    evidence(args.source_dir, args.output_dir)
    build(args.source_dir, args.output_dir)
