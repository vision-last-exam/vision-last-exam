"""Rebuild the local benchmark from the publisher's MP4 and Ground_truth.zip."""

import argparse
from collections import Counter
import csv
from datetime import datetime, timedelta
import hashlib
import json
import math
from pathlib import Path
import struct
import zipfile


VIDEO_SHA = "22db8d97b6b26b8e4d7fecefb689317baac55e329660c45d689ee135be0b98e0"


CSV = "Ground_truth/Full_annotations_2022-6-28_13-9-17"
ARCHIVE_SHA = "d17b275f3c09672bbf5ab9e5bf9330dc2bd54151d7a9d36301beef7210da14cf"
T0 = datetime.fromisoformat("2022-06-28T13:09:17+02:00")
LENGTH, QUERY = 600, 300
# First native sample, then the annotation IDs for each distinct physical run.
# Groups were reviewed against the moving image. ID is NOT an animal ID.
CUTS = {
    "A": (31620, [(127,), (246,), (233,), (133, 391)]),
    "B": (7710, [(357,), (466,)]),
    "C": (25980, [(3, 59, 506), (222,)]),
    "D": (32700, [(375,), (370,), (350,)]),
    "E": (6960, [(504,), (121,), (355,)]),
    "F": (24990, [(185,), (84,), (29,)]),
    "G": (2910, [(473,), (289,)]),
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def annotations(path):
    """Key by native run annotation ID, not row number, time order or bee."""
    require(path.stat().st_size == 40624 and hashlib.sha256(path.read_bytes()).hexdigest()
            == ARCHIVE_SHA, "wrong Ground_truth.zip")
    with zipfile.ZipFile(path) as z:
        for fps, suffix in ((60, ""), (30, "_30fps"), (15, "_15fps")):
            text = z.read(CSV + suffix + ".csv").decode("utf-8-sig")
            rows = {}
            for r in csv.DictReader(text.splitlines()):
                i = int(r["id" if fps == 60 else "row_number"])
                a, b = int(r["start_frame"]), int(r["end_frame"])
                for key, t in (("start_ts", a), ("end_ts", b)):
                    require(datetime.fromisoformat(r[key]) == T0 + timedelta(seconds=t/fps),
                            f"{fps} fps timestamp mismatch in row {i}")
                xy = [float(r[k]) for k in ("origin_x", "origin_y", "end_x", "end_y")]
                require(a < b and i not in rows and all(c.is_integer() for c in xy),
                        f"bad record {i}")
                rows[i] = (a, b, *map(int, xy))
            require(set(rows) == set(range(1, 523)), "unexpected ID set")
            if fps == 60:
                native = rows
            else:
                d = 60 // fps
                converted = Counter((a//d, b//d, *xy) for a, b, *xy in native.values())
                require(converted == Counter(rows.values()), "unexpected downsample conversion")
    return native


def words(*values):
    return struct.pack(f">{len(values)}I", *values)


def box(kind, *parts):
    return words(8 + sum(map(len, parts))) + kind + b"".join(parts)


def excerpt(path, starts, length):
    """Copy complete AVC GOPs, not a new encode. Only for this exact MP4.

    The source has one chunk, one AVC slice per sample, no reorder, an IDR
    every 30 samples, and jittery timestamps. Rebuild the sample tables, not
    the pixels. Do not seek or use a frame-rate converter (drops/duplicates).
    """
    require(path.stat().st_size == 249050235, "wrong native MP4 length")
    raw = path.read_bytes()
    require(hashlib.sha256(raw).hexdigest() == VIDEO_SHA, "wrong native MP4")
    require(length % 30 == 0 and all(s % 30 == 0 and 0 <= s <= 36000-length
                                     for s in starts), "cuts must align to IDRs")
    n = length * len(starts)
    moov = 248618573  # immediately follows this file's contiguous mdat

    def atom(name):
        pos = raw.index(name, moov) - 4
        size, = struct.unpack_from(">I", raw, pos)
        return raw[pos:pos+size]

    def header(name):
        data = bytearray(atom(name))
        data[12:20] = words(0, 0)  # clear creation and modification dates
        off = 28 if name == b"tkhd" else 24
        data[off:off+4] = words(n*100)  # source timescale 6000, now exactly 60/1
        return data

    sizes = struct.unpack_from(">36007I", atom(b"stsz"), 20)
    offsets = [48]  # ftyp + free + mdat header
    for size in sizes:
        offsets.append(offsets[-1] + size)
    require(offsets[-1] == moov, "bad sample sizes")
    payload = []
    selected = []
    for start in starts:
        for t in range(start, start+length):
            # IDR (5) or non-IDR (1); no SEI, extra NAL units or text tracks.
            size, nal = struct.unpack_from(">IB", raw, offsets[t])
            require(size+4 == sizes[t] and nal & 31 == (1 if t % 30 else 5), "bad NAL")
        selected.extend(sizes[start:start+length])
        payload.append(raw[offsets[start]:offsets[start+length]])
    stbl = box(b"stbl", atom(b"stsd"),
               box(b"stts", words(0, 1, n, 100)),
               box(b"stss", words(0, n//30, *range(1, n+1, 30))),
               box(b"stsc", words(0, 1, 1, n, 1)),
               box(b"stsz", words(0, 0, n, *selected)),
               box(b"stco", words(0, 1, 48)))
    minf = box(b"minf", atom(b"vmhd"), atom(b"dinf"), stbl)
    mdia = box(b"mdia", header(b"mdhd"), atom(b"hdlr"), minf)
    trak = box(b"trak", header(b"tkhd"), mdia)
    return raw[:40] + box(b"mdat", *payload) + box(b"moov", header(b"mvhd"), trak)


def events(rows):
    """Return the six native measurements per run, with time relative to its clip."""
    for clip, (first, groups) in CUTS.items():
        t = first + QUERY
        active = {i for i, (a, b, *_) in rows.items() if a <= t <= b}
        ids = [i for g in groups for i in g]
        require(active == set(ids) and len(ids) == len(active), "missing or repeated row")
        require(min(abs(t-k) for row in rows.values() for k in row[:2]) >= 20,
                "query too close to an annotation boundary")
        for group in groups:
            points = [rows[i] for i in group]
            require(all(first <= r[0] < r[1] < first + LENGTH for r in points),
                    "truncated target")
            a, b, *xy = (sum(v)/len(group) for v in zip(*points))
            yield clip, group, (a-first, b-first, *xy)


def ground_truth(rows):
    # Only the publishers' measurements enter these labels. No movie analysis,
    # clock drift adjustment, detected boundary or fitted path is used here.
    gt = {key: [] for key in CUTS}
    for key, _, (a, b, x0, y0, x1, y1) in events(rows):
        bearing = math.degrees(math.atan2(y1-y0, x1-x0))
        gt[key].append([round(a), round(b), round((x0+x1)/2), round((y0+y1)/2),
                        round(bearing) % 360])
    return gt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video", type=Path)
    parser.add_argument("archive", type=Path)
    parser.add_argument("output", type=Path, help="root of the rebuilt task")
    args = parser.parse_args()
    gt = ground_truth(annotations(args.archive))
    starts = [first for first, _ in CUTS.values()]
    ordered = sorted(starts)
    require(all(y-x >= LENGTH for x, y in zip(ordered, ordered[1:])), "overlap")
    video = excerpt(args.video, starts, LENGTH)
    require(len(video) <= 30*1024**2, "media too large")
    assets, tests = args.output/"environment"/"assets", args.output/"tests"
    assets.mkdir(exist_ok=True, parents=True)
    tests.mkdir(exist_ok=True, parents=True)
    (assets/"comb.mp4").write_bytes(video)
    (tests/"gt.json").write_text(json.dumps(gt, indent=2) + "\n", encoding="utf-8")
    print(len(video), hashlib.sha256(video).hexdigest(), "runs", sum(map(len, gt.values())))


if __name__ == "__main__":
    main()
