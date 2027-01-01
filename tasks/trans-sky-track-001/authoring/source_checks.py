"""Local provenance checks. See README.md for the input filenames."""

import csv
import gzip
import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np

TASK = Path(__file__).resolve().parents[1]
ASSETS = Path(os.environ.get("VLE_WORKSPACE_DIR", "/workspace"))


def decode(path, *options):
    raw = subprocess.check_output(
        [
            "ffmpeg",
            "-v",
            "error",
            "-nostdin",
            "-i",
            str(path),
            *options,
            "-pix_fmt",
            "gray",
            "-f",
            "rawvideo",
            "-",
        ]
    )
    return np.frombuffer(raw, dtype=np.uint8).reshape(-1, 688, 1280)


def frames(folder, answer):
    order = [
        ("A", 4, answer["a"]),
        ("B", 5, answer["b"]),
        ("C", 5, list(range(47, 53))),
    ]
    for name, station, rounds in order:
        source = folder / f"DE000{station}.mp4"
        lo, hi = 968 + min(rounds), 969 + max(rounds)
        film = decode(
            source, "-vf", f"trim=start_frame={lo}:end_frame={hi},crop=1280:688:0:0"
        )
        crop = film[np.array(rounds) - min(rounds)]
        video = decode(ASSETS / f"{name}.mp4")
        assert video.shape == crop.shape
        err = np.abs(video.astype(np.int16) - crop)
        print(
            name,
            len(video),
            "frames, maximum and mean absolute difference",
            int(err.max()),
            float(err.mean()),
        )
        assert err.max() <= 4 and err.mean() < 0.02


def radio(folder, answer):
    # Recover every disclosed position and the withheld heights from the heatmaps.
    with (ASSETS / "tracks.csv").open() as stream:
        rows = list(csv.DictReader(stream))
    positions = set()
    heights = {}
    for i in range(36, 41):
        raw = gzip.decompress((folder / f"map1227_{i}.gz").read_bytes())
        a = np.frombuffer(raw, "<i4").reshape(-1, 4)
        start = a[: a[0, 0], 0]
        assert (a[start, 0] == 0xE7F7C9D).all()
        ts = (
            (a[start, 1].astype("i8") * 2**32 + a[start, 2].astype("u4"))
            // 1000
            % 86400
        )
        lat, lon = a[:, 1], a[:, 2]
        ft = (a[:, 3] & 65535) * 25
        sel = np.flatnonzero(
            (lat >= 48000000)
            & (lat < 51000000)
            & (lon >= 7000000)
            & (lon < 11000000)
            & (ft < 52000)
        )
        for j, t in zip(sel, ts[np.searchsorted(start, sel, side="right") - 1]):
            code = f"{a[j, 0] & 0xFFFFFF:06X}"
            utc = f"{t // 3600:02d}:{t // 60 % 60:02d}:{t % 60:02d}"
            positions.add((utc, code, f"{lat[j] * 1e-6:.6f}", f"{lon[j] * 1e-6:.6f}"))
            heights.setdefault(code, []).append((t, int(ft[j])))
    assert len(positions) == len(rows) and all(
        tuple(row.values()) in positions for row in rows
    )
    print(len(rows), "rows,", len(heights), "addresses")
    for code, ft in [(r[0], r[1]) for r in answer["planes"]] + [
        (answer["crossing"], 33000)
    ]:
        lo, hi = (68490, 68560) if code == answer["crossing"] else (68010, 68320)
        levels = [v for t, v in heights[code] if lo <= t <= hi]
        print(code, len(levels), "reports", set(levels))
        assert set(levels) == {ft}


if __name__ == "__main__":
    truth = json.loads((TASK / "tests" / "gt.json").read_text(encoding="utf8"))
    frames(Path(sys.argv[1]), truth)
    radio(Path(sys.argv[2]), truth)
