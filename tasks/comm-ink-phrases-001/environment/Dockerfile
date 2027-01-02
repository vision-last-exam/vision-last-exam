FROM python:3.12-slim AS base
RUN pip install --no-cache-dir numpy pillow scipy

FROM base AS prepare
COPY assets/sources.json /tmp/sources.json
RUN python - <<'PY'
import hashlib
import io
import json
from pathlib import Path
from urllib.request import urlopen
from PIL import Image

out = Path("/crops")
out.mkdir()
for key, spec in json.loads(Path("/tmp/sources.json").read_text()).items():
    with urlopen(spec["url"], timeout=60) as response:
        data = response.read()
    if hashlib.sha256(data).hexdigest() != spec["sha256"]:
        raise ValueError(f"Source changed for {key}")
    with Image.open(io.BytesIO(data)) as image:
        crop = image.convert("RGB").crop(spec["crop"])
        crop.info.clear()
        crop.save(out / f"{key}.png")
PY

FROM base
WORKDIR /workspace
COPY --from=prepare /crops/ /workspace/
CMD ["sleep", "infinity"]
