# syntax=docker/dockerfile:1
FROM python:3.11-slim AS base

RUN sed -i 's|http://deb.debian.org|https://deb.debian.org|g' /etc/apt/sources.list.d/debian.sources \
    && apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates ffmpeg gcc libc6-dev \
    && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir numpy scipy pillow opencv-python-headless

FROM base AS media
RUN python -B - /media/clips <<'PY'
"""Prepare the six silent crops at build time from the authors' public archive."""

import csv
import hashlib
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import quote
from urllib.request import urlopen


BASE = ("https://huggingface.co/datasets/wangyz1999/X-EGO-CS/resolve/"
        "509b250db97a134fa843ae370208a4c51677b380/")
MANIFEST = "a5485a683970cb03db021620a05cec960d67b59d12d9347dabf52dfc602e45ba"
# Output, manifest index, first frame, frame count, SHA-256 of the uncut recording.
WINDOWS = [
    ("ref1", 821, 240, 120, "776a119260cc6dec0fc36f9c47eb945d57a0c6e34e0f7a00588e7c7a8ba6002a"),
    ("m7", 891, 377, 240, "63418fec137a3a1856183f938262781058f57099689743df6c1ba3b25e091019"),
    ("r3", 941, 401, 240, "3a1f561dded5f9963b7a0ce00ebae6748ec1d9b574ca49d1ac058ecfe624a010"),
    ("ref2", 21624, 362, 120, "0e3e0d02c03b7cba09190e34635700c3b7b2a4ebb28b193e97133e45d0d99d77"),
    ("b9", 21504, 755, 240, "e34a3f96862ff0c7d6154c91a09e4e2dba2188b0be70d0c3c05b0925da508d34"),
    ("h6", 21484, 1057, 240, "1632b14705576a642d5dfc53a7b06f5768fb9164f1bb0088e294fd5bdb29b02d"),
]


def fetch(relative, dest, expected):
    for attempt in range(3):
        try:
            with urlopen(BASE + quote(relative), timeout=90) as src, dest.open("wb") as out:
                shutil.copyfileobj(src, out)
            with dest.open("rb") as f:
                if hashlib.file_digest(f, "sha256").hexdigest() != expected:
                    raise OSError("Source checksum mismatch")
            return
        except OSError:
            if attempt == 2:
                raise
            time.sleep(2 ** attempt)


def prepare(output):
    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory() as tmp:
        manifest = Path(tmp) / "clips.csv"
        fetch("manifest/clips.csv", manifest, MANIFEST)
        with manifest.open(encoding="utf-8", newline="") as f:
            paths = [row["video_path"] for row in csv.DictReader(f)]

        def crop(spec):
            stem, idx, first, count, digest = spec
            source = Path(tmp) / (stem + ".mp4")
            fetch(paths[idx], source, digest)
            filters = (f"trim=start_frame={first}:end_frame={first + count},"
                       "crop=860:430:210:146,settb=1/30,setpts=N")
            subprocess.run([
                "ffmpeg", "-nostdin", "-v", "error", "-threads", "3", "-i", str(source),
                "-map", "0:v:0", "-an", "-map_metadata", "-1", "-vf", filters, "-r", "30",
                "-c:v", "libx264", "-preset", "fast", "-threads", "3", "-crf", "20",
                "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(output / source.name)
            ], check=True)
            print(f"Prepared {stem}", flush=True)

        with ThreadPoolExecutor(max_workers=3) as pool:
            list(pool.map(crop, WINDOWS))


if __name__ == "__main__":
    prepare(Path(sys.argv[1]))
PY

FROM base
WORKDIR /workspace
COPY --from=media /media/clips/ /workspace/
COPY assets/ /workspace/
CMD ["sleep", "infinity"]
