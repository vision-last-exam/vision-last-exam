FROM python:3.11-slim AS base

RUN sed -i 's|http://deb.debian.org|https://deb.debian.org|g' /etc/apt/sources.list.d/debian.sources \
    && apt-get update \
    && apt-get install -y --no-install-recommends ffmpeg \
    && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir numpy scipy pillow opencv-python-headless

FROM base AS media
RUN python -B - /media/inputs <<'PY'
"""Build local research inputs from the original publications. See NOTICE."""
import csv
import hashlib
import json
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import urlopen

import numpy as np

CAMERAS = [
    ("DE0004_20261227_160800_773943", "6f7dd3999986ee30e646169875269e6fa3813bba3b0eba2e48ba4d35ecdfefe7"),
    ("DE0005_20261227_160800_339401", "400ffb835219b5264ef93b668d63324b074a4f2950f0f82346b0aca0501f1263"),
]
STAR_URL = ("https://raw.githubusercontent.com/ofrohn/d3-celestial/"
            "7e720a3de062059d4c5400a379146a601d9010e0/data/stars.6.json")
STAR_SHA = "0297b8fa3adfbce1dc26566f61c4abcc1df4f29c6a28729ca06b56d1c6d25602"
# One-based frame selection in the 29-frame intermediate, then a permutation of B.
A = [1, 2, 3, 6, 7, 8, 9, 10, 14, 15, 16, 17, 21, 22, 23, 24, 25, 27, 28, 29]
B = [3, 4, 5, 9, 10, 11, 14, 15, 16, 18, 19, 20, 21, 22, 23, 24, 27, 28]
B = [B[i] for i in [7, 0, 12, 8, 16, 5, 10, 13, 6, 9, 15, 2, 3, 14, 11, 4, 17, 1]]
FF = ["ffmpeg", "-v", "error", "-nostdin", "-y"]


def fetch(url, digest):
    for attempt in range(3):
        try:
            with urlopen(url, timeout=35) as response:
                raw = response.read(16 * 1024 * 1024)
            if hashlib.sha256(raw).hexdigest() != digest:
                raise ValueError(f"Unexpected source content at {url}")
            return raw
        except (OSError, ValueError):
            if attempt == 2:
                raise
            time.sleep(2 ** attempt)


def catalog(target):
    features = json.loads(fetch(STAR_URL, STAR_SHA))["features"]
    rows = sorted((v["id"], v["properties"]["mag"], *v["geometry"]["coordinates"])
                  for v in features if v["properties"]["mag"] <= 5.5)
    with target.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["hip", "mag", "ra_deg", "dec_deg"])
        for hip, mag, ra, dec in rows:
            writer.writerow([hip, mag, f"{ra % 360:.5f}", f"{dec:.5f}"])
    if hashlib.sha256(target.read_bytes()).hexdigest() != "7c7baec356b65cb066e80b42783bd8993e30ecbe3641a49b52f419d47e447876":
        raise ValueError("Star extract mismatch")


def gray(source, *args):
    return subprocess.check_output([*FF, "-i", source, *args, "-pix_fmt", "gray", "-f", "rawvideo", "-"])


def encode(target, frames):
    subprocess.run([*FF, "-f", "rawvideo", "-pix_fmt", "gray", "-s", "1280x688",
                    "-framerate", "2", "-i", "-", "-vf", "scale=in_range=full:out_range=full,format=yuv420p",
                    "-color_range", "pc", "-c:v", "libx264", "-qp", "0", "-g", "1",
                    "-map_metadata", "-1", "-an", target], input=frames, check=True)
    if gray(target) != frames:
        raise ValueError(f"Luma mismatch in {target}")


def prepare(out, tmp):
    out.mkdir(parents=True, exist_ok=True)
    catalog(out / "stars.csv")

    def camera(record):
        name, digest = record
        url = f"https://globalmeteornetwork.org/weblog/DE/{name[:6]}/{name}_detected/{name}_timelapse.mp4"
        path = tmp / f"{name}.mp4"
        path.write_bytes(fetch(url, digest))
        return path

    with ThreadPoolExecutor(max_workers=2) as pool:
        cams = list(pool.map(camera, CAMERAS))
    pair = tmp / "pair.mp4"
    graph = "".join(f"[{i}:v]trim=start_frame=968:end_frame=997,crop=1280:688:0:0,setpts=PTS-STARTPTS[v{i}];"
                    for i in range(2))
    graph += "[v0][v1]vstack=inputs=2,setpts=N/(2*TB)[both]"
    subprocess.run([*FF, "-i", cams[0], "-i", cams[1], "-filter_complex", graph, "-map", "[both]",
                    "-an", "-map_metadata", "-1", "-map_chapters", "-1", "-r", "2", "-frames:v", "29",
                    "-c:v", "libx264", "-g", "1", "-crf", "8", "-pix_fmt", "yuv420p",
                    "-movflags", "+faststart", pair], check=True)
    frames = np.frombuffer(gray(pair), np.uint8).reshape(29, 2, 688, 1280)
    for camera, (name, order) in enumerate([("A", A), ("B", B)]):
        encode(out / f"{name}.mp4", frames[np.asarray(order) - 1, camera].tobytes())
    later = gray(cams[1], "-vf", "trim=start_frame=1015:end_frame=1021,crop=1280:688:0:0")
    if len(later) != 6 * 688 * 1280:
        raise ValueError("Missing frames")
    encode(out / "C.mp4", later)


with TemporaryDirectory() as tmp:
    prepare(Path(sys.argv[1]), Path(tmp))
PY

FROM base
WORKDIR /workspace
COPY --from=media /media/inputs/ /workspace/
COPY assets/ /workspace/
CMD ["sleep", "infinity"]
