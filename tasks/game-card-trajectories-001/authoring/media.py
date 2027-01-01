"""Check all decoded frames against the pinned source crops and signed burst order."""

import hashlib
import json
import math
import sys
from pathlib import Path

import av
import numpy as np
from export import HERE, crops, order, rearrange, resize, timeline

ROOT = HERE.resolve()

TAGS = {
    "major_brand": "isom",
    "minor_version": "512",
    "compatible_brands": "isomiso2avc1mp41",
}
VIDEO_TAGS = {
    "language": "und",
    "handler_name": "VideoHandler",
    "vendor_id": "[0][0][0][0]",
}


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


# FFmpeg includes a standard empty ilst in a 61-byte user-data box.
EMPTY_UDTA = b"\x00\x00\x00=udta\x00\x00\x005meta\x00\x00\x00\x00\x00\x00\x00!hdlr\x00\x00\x00\x00\x00\x00\x00\x00mdirappl\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x08ilst"


def boxes(data, start, end):
    while start < end:
        n = int.from_bytes(data[start : start + 4], "big")
        tag = data[start + 4 : start + 8]
        check(8 <= n <= end - start, "unexpected box size")
        yield tag, start + 8
        if tag in (b"moov", b"trak", b"mdia"):
            yield from boxes(data, start + 8, start + n)
        start += n


def frames(video):
    check(len(video.streams) == len(video.streams.video) == 1, "unexpected tracks")
    stream = video.streams.video[0]
    stream.thread_count = 1
    check(video.metadata == TAGS and stream.metadata == VIDEO_TAGS, "unexpected tags")
    check(
        stream.codec_context.name == "h264" and stream.pix_fmt == "yuv420p",
        "bad encoding",
    )
    check(stream.average_rate == 30 and stream.frames == 570, "bad rate or frame count")
    check(
        video.duration == 19000000 and stream.duration * stream.time_base == 19,
        "bad duration",
    )
    check(video.start_time == stream.start_time == 0, "nonzero start")
    avcc = stream.codec_context.extradata
    check(avcc[0] == 1, "expected AVC configuration record")
    size = (avcc[4] & 3) + 1
    for packet in video.demux(stream):
        data = bytes(packet)
        pos = 0
        while pos < len(data):
            n = int.from_bytes(data[pos : pos + size], "big")
            pos += size
            check(0 < n <= len(data) - pos, "bad NAL length")
            check(data[pos] & 31 in (1, 5), "unexpected H.264 NAL unit, including SEI")
            pos += n
        for f in packet.decode():
            check(not f.is_corrupt and not list(f.side_data), "corrupt or tagged frame")
            check((f.width, f.height) == (896, 504), "bad frame dimensions")
            yield f


def psnr(mse):
    return round(10 * math.log10(255**2 / max(mse, 1e-12)), 2)


def gradient_counts(a, b):
    good = total = 0
    for axis in (0, 1):
        x = np.diff(a.astype(np.int16), axis=axis)
        y = np.diff(b.astype(np.int16), axis=axis)
        mask = np.abs(x) >= 24
        good += np.count_nonzero(mask & (np.sign(x) * y * 2 >= np.abs(x)))
        total += np.count_nonzero(mask)
    return good, total


def audit(src, dest, code, cut, clicks, digest):
    check(
        hashlib.sha256(src.read_bytes()).hexdigest() == digest, "source hash mismatch"
    )
    data = dest.read_bytes()
    for tag, i in boxes(data, 0, len(data)):
        check(tag not in (b"meta", b"uuid"), "unexpected metadata box")
        if tag == b"udta":
            check(
                data[i - 8 : i - 8 + len(EMPTY_UDTA)] == EMPTY_UDTA,
                "nonempty user data",
            )
        if tag in (b"mvhd", b"tkhd", b"mdhd"):
            length = 16 if data[i] else 8
            check(
                not any(data[i + 4 : i + 4 + length]),
                "nonzero creation/modification timestamp",
            )
    start, end, left, top, w, h = cut
    name = dest.stem
    mapping, signed = rearrange(name)
    clock = timeline(name, cut)
    offsets = crops(name)
    prefix = 561 - 9 * len(signed)
    check(len(clock) == len(offsets) == len(mapping) == 570, "bad layout")
    check(sorted(mapping) == list(range(570)), "not a permutation")
    check(sorted(map(abs, signed)) == list(range(1, len(signed) + 1)), "burst IDs")
    check(sorted(set(clock)) == list(range(start, end + 1)), "source frame omitted")
    check(all(x <= y for x, y in zip(clock, clock[1:])), "nonmonotone timeline")
    check(
        clock[prefix - 1 :] == list(range(end - 570 + prefix, end + 1)),
        "non-native join",
    )
    for k, (x0, y0) in enumerate(offsets):
        check(x0 in range(0, 65, 2) and y0 in range(0, 37, 2), "invalid offset")
        if not prefix <= k < 561:
            check(mapping[k] == k and (x0, y0) == (32, 18), "altered fixed region")
    for i, value in enumerate(signed):
        k = prefix + 9 * (abs(value) - 1)
        slot = prefix + 9 * i
        expected = list(range(slot, slot + 9))
        if value < 0:
            expected.reverse()
        check(mapping[k : k + 9] == expected, "burst order or direction")
        check(len(set(offsets[k : k + 9])) == 1, "crop changed within a burst")

    full, local, critical, absolute, bursts = [], [], [], [], []
    chroma = [[], []]
    hits = edges = 0
    with av.open(str(src)) as raw:
        st = raw.streams.video[0]
        st.thread_count = 1
        scale = st.width / 640
        source = np.empty((end - start + 1, 810, 960), dtype=np.uint8)
        count = 0
        for j, f in enumerate(raw.decode(video=0)):
            if j < start:
                continue
            if j > end:
                break
            source[j - start] = resize(f, cut).to_ndarray()
            count += 1
        check(count == len(source), "truncated original")

    with av.open(str(dest)) as video:
        for k, frame in enumerate(frames(video)):
            check(k < 570 and frame.pts * frame.time_base * 30 == k, "unexpected PTS")
            j = clock[mapping[k]]
            x0, y0 = offsets[k]
            original = source[j - start]
            packed = frame.to_ndarray()
            # Derive each plane directly, independently of export.reframe.
            ref = original[y0 : y0 + 504, x0 : x0 + 896]
            obs = packed[:504]
            orig_uv = original[540:].reshape(2, 270, 480)
            out_uv = packed[504:].reshape(2, 252, 448)
            u0, v0 = x0 // 2, y0 // 2
            for q in range(2):
                tile = orig_uv[q, v0 : v0 + 252, u0 : u0 + 448]
                delta = np.subtract(tile, out_uv[q], dtype=np.float32)
                chroma[q].append((float(np.mean(delta**2)), k, j))
            diff = np.subtract(ref, obs, dtype=np.float32)
            absolute.append(float(np.abs(diff).mean()))
            np.square(diff, out=diff)
            full.append((float(diff.mean()), k, j))
            if prefix <= k < 561:
                bursts.append(full[-1])
            pts = [
                (
                    round((u * scale - left) * 960 / w) - x0,
                    round((v * scale - top) * 540 / h) - y0,
                )
                for u, v in clicks.get(str(j), [])
            ]
            for index, (x, y) in enumerate(pts):
                patch = diff[y - 24 : y + 24, x - 24 : x + 24]
                check(patch.shape == (48, 48), "marker outside crop")
                local.append((float(patch.mean()), k, j, index))
                near = any(
                    a != index and math.hypot(x - u, y - v) <= 48
                    for a, (u, v) in enumerate(pts)
                )
                if (
                    near
                    or (code == "7311" and 590 <= j <= 660)
                    or (code == "9075" and 508 <= j <= 565)
                ):
                    critical.append(local[-1])
                    roi = np.s_[max(0, y - 48) : y + 48, max(0, x - 80) : x + 80]
                    p, q = gradient_counts(ref[roi], obs[roi])
                    hits += p
                    edges += q
    check(len(full) == 570, "missing output frames")
    check(len(bursts) == 9 * len(signed), "incomplete burst coverage")
    check(len(local) == 4 * sum(str(j) in clicks for j in clock), "marker count")
    result = dict(
        sha256=hashlib.sha256(data).hexdigest(),
        bytes=len(data),
        source_sha256=digest,
        source_frames=end - start + 1,
        repeated_samples=570 - len(set(clock)),
        first_burst_source=clock[prefix],
        signed_bursts=len(signed),
        reversed_bursts=sum(v < 0 for v in signed),
        frames=len(full),
        audio_tracks=0,
        Y_MAE=round(sum(absolute) / len(full), 3),
    )
    for key, items in (
        ("full", full),
        ("bursts", bursts),
        ("U", chroma[0]),
        ("V", chroma[1]),
        ("centers", local),
        ("critical", critical),
    ):
        if items:
            worst, *where = max(items)
            result[key] = dict(
                n=len(items),
                dB=psnr(sum(p[0] for p in items) / len(items)),
                min_dB=psnr(worst),
                worst=where,
            )
    result["edge_retention"] = round(hits / edges, 4) if edges else None
    result["alerts"] = [
        key
        for key, limit in (("full", 30), ("centers", 26), ("critical", 26))
        if key in result and result[key]["min_dB"] < limit
    ]
    return result


if __name__ == "__main__":
    sources = Path(sys.argv[1])
    assets = ROOT.parent / "environment" / "assets"
    hashes = {
        r["id"]: r["sha256"]
        for r in json.loads((ROOT / "source_ranges.json").read_text())
    }
    clicks = json.loads((ROOT / "centers.json").read_text())
    check(
        {p.name for p in assets.iterdir()} == {f"{c}.mp4" for c in order()},
        "unexpected asset",
    )
    report = {}
    for name, (code, cut) in order().items():
        report[name] = audit(
            sources / f"video_{code}.mp4",
            assets / f"{name}.mp4",
            code,
            cut,
            clicks[code],
            hashes[code],
        )
        print(name, report[name]["alerts"], file=sys.stderr, flush=True)
    print(json.dumps(report, indent=2))
