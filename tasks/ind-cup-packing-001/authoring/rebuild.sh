#!/bin/bash
# Run in an empty scratch directory. The two originals have front-loaded indexes.
set -eu
base='https://huggingface.co/datasets/galafinger/factory-egocentric-sample/resolve/f242f19cd53d63b6ea8eb161780d7d1887f179e5'
for eye in left right; do
    curl -fLsS --max-filesize 30000000 --range 0-29999999 \
        "$base/videos/observation.images.head_$eye/chunk-000/file-004.mp4" -o "$eye.mp4"
done
curl -fLsS "$base/meta/camera_intrinsics.json" -o camera.json
python3 - <<'PY'
import hashlib
from pathlib import Path
for file, digest in {
    "left.mp4": "2037d566d932e61618a72d87481a12ad8dc719b1ff7f2a7ff76d07e72636284c",
    "right.mp4": "8db2ed9a8cbb422c42c35108f46f1aac72a2c48f2cf38115ab4a75c1ce8a611d",
    "camera.json": "4a5b11b2da5d292a1d5ee567489b4247ce96bec22ed9e4b3d9266153cdaa0c32",
}.items():
    assert hashlib.sha256(Path(file).read_bytes()).hexdigest() == digest
PY
ffmpeg -threads 1 -filter_threads 1 -v error -i left.mp4 \
  -vf 'trim=start_frame=45:end_frame=435,setpts=PTS-STARTPTS,crop=1040:800:260:0' \
  -frames:v 390 -map_metadata -1 -an -c:v libx264 -threads 1 -crf 13 -pix_fmt yuv420p \
  -movflags +faststart -y packing.mp4
