"""Reconstruct key and (optionally) video from the identified dataset revision.

Run in the task root. Pass a local snapshot directory. The lightweight
default checks the JSON artifacts, logged turns, indices and replay.
--pixels also decodes the raw videos. --render PATH regenerates the MP4.
"""

import argparse
import hashlib
import json
import subprocess
from pathlib import Path

import cv2 as cv
import numpy as np
from scipy.optimize import isotonic_regression

cv.setNumThreads(1)


def sha(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def read(path):
    return json.loads(Path(path).read_text())


def states(raw, moves):
    # Read the eight slots from the published scrambled facelets. Cycle
    # adjacent face names forward for each recorded move. No solver imports.
    slots = ["URF", "UFL", "ULB", "UBR", "DFR", "DLF", "DBL", "DRB"]
    inds = [
        [9, 10, 21],
        [7, 19, 39],
        [1, 37, 48],
        [3, 46, 12],
        [30, 27, 16],
        [28, 45, 25],
        [34, 54, 43],
        [36, 18, 52],
    ]
    p = {
        (frozenset(a), k): raw[i - 1]
        for a, u in zip(slots, inds, strict=True)
        for k, i in zip(a, u, strict=True)
    }
    cycles = {
        "U": "FLBR",
        "R": "UBDF",
        "F": "URDL",
        "D": "FRBL",
        "L": "UFDB",
        "B": "ULDR",
    }
    assert len(p) == 24

    def read_corner():
        return ["URFDLB".index(p[frozenset("URF"), s]) + 1 for s in "URF"]

    history = [read_corner()]
    for token in moves:
        face = token[0]
        spin = 1 if len(token) == 1 else -1
        assert face in cycles and token[1:] in ("", "'")
        ring = cycles[face]

        def turn(k, ring=ring, spin=spin):
            return ring[(ring.index(k) + spin) % 4] if k in ring else k

        new = {}
        for (loc, k), sticker in p.items():
            if face in loc:
                loc, k = frozenset(map(turn, loc)), turn(k)
            new[loc, k] = sticker
        p = new
        history.append(read_corner())
    assert all(k == z for (loc, k), z in p.items())
    return history


def sampling(times, split, media, offset):
    n = len(times)
    m = round(n * split / 100)
    progress = np.linspace([2, m + 2], [m - 2, n - 2], 240, axis=1)
    rate = media["measured_fps"]
    fps = rate["numerator"] / rate["denominator"]
    targets = (np.interp(progress.ravel() - 0.5, np.arange(n), times) + offset) * fps
    j = np.arange(len(targets))
    u = isotonic_regression(targets - j).x
    indices = np.rint(np.clip(u, 0, media["frame_count"] - len(j))).astype(int) + j
    assert np.all(np.diff(indices) > 0)
    return (
        indices,
        progress[:, [0, -1]].astype(int),
        float(np.max(abs(indices - targets)) / fps),
    )


def mask(im):
    h, s, v = cv.split(cv.cvtColor(im, cv.COLOR_BGR2HSV))
    y, r, b = cv.split(cv.cvtColor(im, cv.COLOR_BGR2YCrCb))
    blue, green, red = cv.split(im.astype("int16"))
    keep = (
        ((h < 22) | (h >= 171))
        & (s < 162)
        & (s > 23)
        & (r > 133)
        & (r < 173)
        & (v >= 83)
        & (b < 137)
        & (b > 80)
    )
    keep &= (
        (red - green >= 6)
        & (red - blue > 10)
        & (green - blue > -17)
        & (green - blue < 47)
    )
    st = cv.morphologyEx(
        keep.astype("uint8"),
        cv.MORPH_OPEN,
        cv.getStructuringElement(cv.MORPH_ELLIPSE, (9, 9)),
    )
    st = cv.erode(st, cv.getStructuringElement(cv.MORPH_ELLIPSE, (5, 5)))
    return y * st


def crop(video, indices, expected):
    cap = cv.VideoCapture(str(video), cv.CAP_FFMPEG, [cv.CAP_PROP_N_THREADS, 3])
    selected = set(indices)
    images = []
    try:
        for j in range(indices[-1] + 1):
            assert cap.grab()
            if j in selected:
                ok, a = cap.retrieve()
                assert ok and a.shape == (1920, 1080, 3)
                small = cv.resize(a, (270, 480), interpolation=cv.INTER_AREA)
                images.append(small[160:352, 24:236].copy())
    finally:
        cap.release()
    assert len(images) == 480
    assert hashlib.sha256(np.stack(images).tobytes()).hexdigest() == expected
    return np.stack([mask(i) for i in images]).reshape(2, 240, 192, 212)


def render(target, clips, seq, crf):
    args = [
        "ffmpeg",
        "-n",
        "-nostdin",
        "-v",
        "error",
        "-threads",
        "1",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "gray",
        "-s",
        "212x192",
        "-r",
        "10",
        "-i",
        "-",
        "-map_metadata",
        "-1",
        "-an",
        "-c:v",
        "libx264",
        "-threads",
        "2",
        "-pix_fmt",
        "yuv420p",
        "-preset",
        "slow",
        "-x264-params",
        "keyint=240:min-keyint=240:scenecut=0:open-gop=0",
        "-crf",
        str(crf),
        "-movflags",
        "+faststart",
        str(target),
    ]
    with subprocess.Popen(args, stdin=subprocess.PIPE) as proc:
        for i, b, d in seq:
            proc.stdin.write(clips[i][b, ::d].tobytes())
        proc.stdin.close()
        assert proc.wait() == 0
    print(
        "encoded sha256",
        sha(target),
        "identical bytes",
        sha(target) == sha("environment/assets/input.mp4"),
    )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("snapshot", type=Path)
    ap.add_argument("--pixels", action="store_true")
    ap.add_argument("--render", type=Path)
    args = ap.parse_args()
    meta = read("authoring/sources.json")
    data = read("environment/assets/recorder.json")
    manifest = args.snapshot / "dataset/manifest.json"
    assert sha(manifest) == meta["manifest_sha256"]
    folder = {x["capture_id"]: x for x in read(manifest)["captures"]}
    records = meta["takes"]
    seq = meta["sequence"]
    demos = meta.get("demos", 0)
    logs = data.get("examples", []) + data.get("queries", data.get("logs", []))
    assert len(logs) == len(records) == len(set(y["capture"] for y in records))
    assert sorted((i, b) for i, b, d in seq) == [
        (i, b) for i in range(len(logs)) for b in (0, 1)
    ]
    assert set(d for _, _, d in seq) <= set([-1, 1])
    assert seq[: 2 * demos] == [[i, b, 1] for i in range(demos) for b in (0, 1)]
    clips = []
    hist = []
    cuts = []
    errors = []
    for i, (take, tokens) in enumerate(zip(records, logs, strict=True)):
        item = folder[take["capture"]]
        assert item["source_status"] == "approved-for-public-redistribution"
        artifacts = {a["role"]: a for a in item["artifacts"]}
        for role, key in [
            ("video", "video_sha"),
            ("ble_session", "sensor_sha"),
            ("scramble", "scramble_sha"),
        ]:
            info = artifacts[role]
            assert info["public_license"] == "CC-BY-SA-4.0"
            assert info["sha256"] == take[key]
            if role != "video" or args.pixels or args.render:
                assert sha(args.snapshot / info["path"]) == take[key]
        log = read(args.snapshot / artifacts["ble_session"]["path"])
        raw = read(args.snapshot / artifacts["scramble"]["path"])
        assert raw["capture_id"] == take["capture"] and all(
            raw["derivation"]["verification"].values()
        )
        moves = [m["move"] for m in log["moves"]]
        assert tokens == moves
        times = np.array([m["t_ms"] for m in log["moves"]]) * 0.001
        assert np.all(np.diff(times) >= 0)
        split = take.get("fraction", 50)
        assert split in (40, 50, 60) and (i >= demos or split == 50)
        frames, edges, err = sampling(
            times, split, artifacts["video"]["media"], take["offset"]
        )
        assert frames.tolist() == take["frame_indices"]
        errors.append(err)
        cuts.append(edges)
        hist.append(states(raw["initial_state"]["facelets"], moves))
        if args.pixels or args.render:
            clips.append(
                crop(
                    args.snapshot / artifacts["video"]["path"],
                    frames,
                    take["pixel_sha"],
                )
            )
            print("capture", i + 1, "OK", flush=True)
    rows = []
    for i, b, d in seq[2 * demos :]:
        edge = cuts[i][b, int(d > 0)]
        rows.append(
            [
                i + 1 - demos,
                (b + 1) * d,
                *([records[i]["fraction"]] if "fraction" in records[i] else []),
                *hist[i][edge],
            ]
        )
    assert {"states": rows} == read("tests/gt.json")
    print(
        len(logs),
        "solves",
        sum(map(len, logs)),
        "turns",
        len(seq) * 240,
        "frames",
        len(rows),
        "matching answers",
    )
    print(
        "maximum displacement from nominal time after sampling",
        round(max(errors), 6),
        "s",
    )
    if args.render:
        render(args.render, clips, seq, meta["crf"])


if __name__ == "__main__":
    main()
