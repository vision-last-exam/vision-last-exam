# G stays upstream. Only a verified, silent crop enters the evaluation image.
FROM python:3.12-slim AS crop
RUN python -m pip install --no-cache-dir --only-binary=:all: imageio-ffmpeg==0.6.0
RUN python - <<'PY'
import hashlib
from pathlib import Path
import subprocess
from urllib.request import urlopen
import imageio_ffmpeg

url = "https://cmp.felk.cvut.cz/~cechj/ME/show_videos/cuts/sub16-2.mp4"
with urlopen(url, timeout=60) as response:
    data = response.read(8 * 1024 * 1024)
if hashlib.sha256(data).hexdigest() != "368dbd338136e06689439c49dd18187c7cb84fb0cdd6cb0d24b8a34ed8346d2c":
    raise ValueError("MEVIEW input checksum mismatch")
Path("/input.mp4").write_bytes(data)
ff = [imageio_ffmpeg.get_ffmpeg_exe(), "-loglevel", "error"]
subprocess.run(ff + [
    "-i", "/input.mp4", "-an", "-map_metadata", "-1", "-vf",
    "trim=start_frame=37:end_frame=63,setpts=PTS-STARTPTS,crop=500:500:678:24",
    "-c:v", "libx264", "-crf", "10", "-threads", "16", "-x264-params", "asm=0",
    "-r", "30", "-frames:v", "24", "/G.mp4",
], check=True)
frames = subprocess.check_output(ff + [
    "-i", "/G.mp4", "-fps_mode", "passthrough", "-f", "rawvideo", "-pix_fmt", "yuv420p", "-",
])
if hashlib.sha256(frames).hexdigest() != "21af9d46a62438c304dbf67190c03dfc24c425892c649ed8e2dd53c5e32c1b0d":
    raise ValueError("G does not match the 24 pilot frames")
PY

FROM python:3.12-slim
RUN python -m pip install --no-cache-dir --only-binary=:all: numpy pillow scipy opencv-python-headless
WORKDIR /workspace
COPY assets/ /workspace/
COPY --from=crop /G.mp4 /workspace/G.mp4
CMD ["sleep", "infinity"]
