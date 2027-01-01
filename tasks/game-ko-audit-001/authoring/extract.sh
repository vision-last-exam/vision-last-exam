#!/usr/bin/env bash
set -euo pipefail
mkdir -p "$2"
python3 - "$1" <<'PY'
import hashlib,sys
from pathlib import Path
assert hashlib.sha256(Path(sys.argv[1]).read_bytes()).hexdigest()=="1306d6adb07158e9b669ed59688fc64c6c7a77b2c484e48922943ebbd9e01c82"
PY
tmp=$(mktemp -d)
trap 'rm -f "$tmp/page.png"; rmdir "$tmp"' EXIT
pdftoppm -scale-to 2700 -png -singlefile -f 137 -l 137 "$1" "$tmp/page"
python3 - "$tmp/page.png" "$2" <<'PY'
from pathlib import Path
from PIL import Image
import sys
page=Image.open(sys.argv[1])
assert page.size==(1761,2700)
# Share the boundary so neither row of labels is split.
page.crop((0,0,1761,1792)).save(Path(sys.argv[2])/'board.png')
page.crop((0,1776,1761,2700)).save(Path(sys.argv[2])/'register.png')
PY
