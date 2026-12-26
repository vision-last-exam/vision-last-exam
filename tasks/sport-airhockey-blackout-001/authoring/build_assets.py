"""Derive the video and authoritative ledger from the PUCK static-camera logs."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import random
import re
import subprocess
import zipfile

import imageio_ffmpeg
import numpy as np

# (static recording, tick at the end of A, number of omitted ticks)
CUTS = [
    (3, 78, 21),
    (3, 464, 25),
    (7, 839, 21),
    (9, 2691, 21),
    (3, 613, 17),
    (3, 1153, 17),
    (3, 1834, 9),
    (3, 2215, 9),
    (3, 2519, 17),
    (3, 2682, 17),
    (4, 100, 9),
    (4, 227, 21),
    (4, 1134, 13),
    (4, 2058, 13),
    (4, 2502, 21),
    (5, 746, 21),
    (5, 1335, 9),
    (5, 1985, 21),
    (5, 2566, 25),
    (5, 2710, 17),
    (6, 1116, 21),
    (6, 1241, 13),
    (6, 2618, 13),
    (7, 282, 17),
    (7, 1346, 13),
    (8, 427, 21),
    (8, 577, 21),
    (8, 1223, 17),
    (8, 2109, 21),
    (8, 2484, 25),
    (9, 599, 21),
    (9, 1877, 25),
]
# (static recording, first departure tick). Each comes from a distinct additional return.
UNMATCHED = [
    (4, 776),
    (5, 555),
    (8, 2792),
    (5, 2921),
    (9, 41),
    (3, 859),
    (8, 1341),
    (9, 1300),
]
# SHA-256 of each uncompressed data.log and ground_truth.csv, respectively.
HASHES = {
    3: (
        "534c2339fdc9638385395ec00446a5752c70c4555cacfa06631accf5839b78b5",
        "4fa78cee5d4ad817ffa73eb04186107d0ce1c642b530a84f828d83b124fa1951",
    ),
    4: (
        "d88c01eb8c2ac442860b76360edd09472c9c9274e22a51511983c8080a34d1a8",
        "3e4d9ce67db656adf552b7e14ea487e6f334d6aa4f7d96ce02d58523e3027c69",
    ),
    5: (
        "59bd4bfe263be46fe3c52869ae5158fce1dac68807a4e2e82f043d5d9c90fe8f",
        "2ae44ab6fa3908001c37d3508206103a6b4538d0edada3e4bb78d8c9bac552d5",
    ),
    6: (
        "6ffff7eb23015d125a951b71f35af63d6c1effdff2c9d92eb94e3ae3653fb85f",
        "134c7c4e450fa8b5539bcddb4c243c2b8fdffc2e490143f842b6f37106296080",
    ),
    7: (
        "fae6f56e96e0166c4967e253f21bbbd6c76431f297c46a6402d6ddf55913e97a",
        "fb583648b926655fe1111829771dbe0676346d6be510b066f12c3fbd481b8e9e",
    ),
    8: (
        "4b898309062a79602d93ef2bc680a685f9cb10fbf14b865aabb6feebb2d611c0",
        "299a12937e39c16870a0442f46b7bc2cbe3eb2a8c4cf1663309dd6c3749feff5",
    ),
    9: (
        "8c939e7671ecf24b92c02f65b7862b7504047f0859f743e15bfe1188cac4fa22",
        "bade8435a95506bb38913de2ca5aa1b3fd3fe7e6c647c821cf072da13e26ea91",
    ),
}


def decode(data):
    # Binary address-event bottles quoted by the YARP recorder.
    escapes = {b"n": b"\n", b"r": b"\r", b"0": b"\0", b"\\": b"\\", b'"': b'"'}
    times, packets = [], []
    for line in data.split(b"\n"):
        if not line:
            continue
        _, timestamp, kind, _, payload = line.split(b" ", 4)
        assert kind == b"AE" and payload[0] == payload[-1] == 34
        raw = re.sub(rb"\\(.)", lambda m: escapes[m[1]], payload[1:-1])
        packets.append(np.frombuffer(raw, "<u4"))
        times.append(float(timestamp))
    times = np.array(times) - times[0]
    assert np.all(np.diff(times) >= 0)
    words = np.concatenate(packets)
    # The constant bit 11 in this recording is outside the 640-column address.
    x, y = (words >> 1) & 1023, (words >> 12) & 1023
    assert np.all((words & 2048) != 0)
    assert x.max() < 640 and y.max() < 480
    return np.repeat(times, list(map(len, packets))), x, y, words & 1


def image(events, tick):
    t, x, y, p = events
    clip = slice(*np.searchsorted(t, [(tick - .5) / 100, (tick + .5) / 100]))
    # Retain the last observed polarity at each address. Idle pixels stay gray.
    rows, cols = y[clip], x[clip]
    mask = (80 <= rows) & (rows < 352)
    addr = (rows[mask] - 80) * 640 + cols[mask]
    positions, take = np.unique(addr[::-1], return_index=True)
    frame = np.full(272 * 640, 127, np.uint8)
    frame[positions] = 255 * p[clip][mask][::-1][take]
    assert len(positions) > 10
    return frame.reshape(272, 640)


def collect(archive):
    frames, centers = {}, {}
    for recording, digests in HASHES.items():
        data = []
        for name, expected in zip(["data.log", "ground_truth.csv"], digests):
            raw = archive.read(f"air-hockey-datasets/static_camera/{recording}/data/{name}")
            if hashlib.sha256(raw).hexdigest() != expected:
                raise ValueError(f"Unexpected source member {recording}/{name}")
            data.append(raw)
        events = decode(data[0])
        labels = np.loadtxt(io.BytesIO(data[1]))
        # In these files columns 1,2 are row limits and 3,4 are column limits.
        for t, ymin, ymax, xmin, xmax, _ in labels:
            tick = round(t * 100)
            assert abs(t * 100 - tick) < 1e-6
            assert (recording, tick) not in centers
            centers[recording, tick] = ((xmin + xmax) / 2, (ymin + ymax) / 2)
        starts = [(e - 7, e + gap + 8) for k, e, gap in CUTS if k == recording]
        starts += [(start, start + 7) for k, start in UNMATCHED if k == recording]
        for start, end in starts:
            for tick in range(start, end + 1):
                key = recording, tick
                assert key not in frames and key in centers
                frames[key] = image(events, tick)
    return frames, centers


def encode(path, frames):
    cmd = [
        imageio_ffmpeg.get_ffmpeg_exe(), "-v", "error", "-y", "-f", "rawvideo",
        "-pixel_format", "gray", "-video_size", "640x272", "-framerate", "100",
        "-i", "pipe:0", "-map", "0:v:0", "-an", "-sn", "-dn", "-map_metadata", "-1",
        "-fflags", "+bitexact", "-flags:v", "+bitexact", "-metadata", "encoder=",
        "-metadata:s:v", "encoder=", "-c:v", "libx264", "-threads", "1",
        "-crf", "0", "-preset", "medium", "-g", "8", "-sc_threshold", "0",
        "-pix_fmt", "gray", "-color_range", "pc", "-bsf:v", "filter_units=remove_types=6",
        "-movflags", "+faststart", str(path),
    ]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
        for frame in frames:
            proc.stdin.write(frame.tobytes())
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError("Video encoder failed")
    if path.stat().st_size > 25 * 1024**2:
        raise ValueError("Asset budget exceeded")


def build(zip_path, root):
    with zipfile.ZipFile(zip_path) as source:
        frames, centers = collect(source)
    rng = random.Random(0x2A9F34F1C5B8D346)
    a = rng.sample(CUTS, len(CUTS))
    b = [(k, e + gap + 1) for k, e, gap in CUTS] + UNMATCHED
    rng.shuffle(b)
    assert len(b) == len(set(b)) == 40
    keys = []
    rows = []
    for k, e, gap in a:
        keys.extend((k, j) for j in range(e - 7, e + 1))
        # Search the entire uncut return. Python max selects the first tie.
        peak = max(range(-7, gap + 9), key=lambda t: centers[k, e + t][1])
        x, y = centers[k, e + peak]
        assert 1 < peak < gap and y > max(centers[k, e][1], centers[k, e + gap + 1][1])
        rows.append([b.index((k, e + gap + 1)) + 1, gap, peak, int(x + .5)])
    for k, start in b:
        keys.extend((k, j) for j in range(start, start + 8))
    assert len(keys) == len({hashlib.sha256(frames[key]).digest() for key in keys}) == 576
    assets = root / "environment" / "assets"
    assets.mkdir(parents=True, exist_ok=True)
    encode(assets / "input.mp4", (frames[key] for key in keys))
    body = json.dumps({"turns": rows}) + "\n"
    (root / "tests").mkdir(exist_ok=True)
    (root / "tests" / "gt.json").write_text(body)
    (root / "solution").mkdir(exist_ok=True)
    script = root / "solution" / "solve.sh"
    script.write_text("""#!/usr/bin/env bash
set -euo pipefail
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"
cat > "$workspace/answer.json" <<'EOF'
""" + body + "EOF\n")
    script.chmod(0o755)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("archive", type=Path)
    parser.add_argument("--output", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    build(args.archive, args.output)
