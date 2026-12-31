"""Assign every recording from metadata alone. No images, audio or estimates."""

from pathlib import Path
import csv
import hashlib
import json
import sys

CSV_SHA = "a0d185b84ab65162cf65146792119e1d51ca0a089541693514739a6e2488470a"


def schedule(path):
    if hashlib.sha256(path.read_bytes()).hexdigest() != CSV_SHA:
        raise ValueError("upstream table checksum mismatch")
    with path.open(newline="") as f:
        rows = list(csv.DictReader(f))
    rooms = {"ws-kitchen": [], "vgg-mrcr": []}
    for row in rows:
        if (
            row["container_id"],
            row["liquid"],
            row["water_temperature"],
            row["clean"],
            row["bg-noise"],
        ) != ("container_41", "water_normal", "normal", "yes", "no"):
            continue
        start, end = float(row["start_time"]), float(row["end_time"])
        rooms[row["setting"]].append(f"{row['video_id']}_{start:.1f}_{end:.1f}.mp4")
    test, cal = map(sorted, rooms.values())
    if len(test) != 12 or len(cal) != 7 or len(set(test + cal)) != 19:
        raise ValueError("unexpected calibration or query pool")
    # Cross four start fractions with three end fractions in capture order.
    # Even the shortest interval (20%) leaves a guard between windows.
    queries = [
        (name, 30 + 4 * (i // 3), 70 - 4 * (i % 3)) for i, name in enumerate(test)
    ]
    refs = [(name, pct) for pct in (42, 66, 54) for name in cal][:20]

    def key(x):
        return hashlib.sha256(f"{x[0]}:{x[1]}".encode()).digest()

    return dict(queries=sorted(queries, key=key), references=sorted(refs, key=key))


def frame(n, percent):
    return round((n - 1) * percent / 100)


if __name__ == "__main__":
    print(json.dumps(schedule(Path(sys.argv[1])), indent=2))
