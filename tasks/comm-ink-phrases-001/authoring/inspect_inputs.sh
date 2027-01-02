#!/usr/bin/env bash
# Export only the two actual solver inputs for local inspection.
set -euo pipefail
root="$(cd -- "$(dirname -- "$0")/.." && pwd)"
out="${1:?provide a new output directory}"
mkdir "$out"
image="$(docker build -q "$root/environment")"
cid="$(docker create --network none "$image")"
trap 'docker rm "$cid" >/dev/null' EXIT
for file in A.png B.png; do
    docker cp "$cid:/workspace/$file" "$out/$file"
done
docker run --rm --network none -i "$image" python - <<'PY'
import hashlib
from pathlib import Path
from PIL import Image

expected = {
    "A.png": ((1680, 370), "2902a84d940de85dc13d6d45bbb2e2a39977ff69e8ea13db0229e166da3c39a5"),
    "B.png": ((1640, 400), "2abcf70fcee6adfbcd854cafe97220ac735a60c5e0bff414c164a79498ec4390"),
}
assert {p.name for p in Path("/workspace").iterdir()} == set(expected)
for name, (size, digest) in expected.items():
    path = Path("/workspace") / name
    with Image.open(path) as im:
        assert im.mode == "RGB" and im.size == size and not im.info, name
        actual = hashlib.sha256(im.tobytes()).hexdigest()
        print(name, size, "PNG", hashlib.sha256(path.read_bytes()).hexdigest(), "RGB", actual)
        if actual != digest:
            raise SystemExit(f"Decoded pixels differ from the reported trial for {name}")
PY
