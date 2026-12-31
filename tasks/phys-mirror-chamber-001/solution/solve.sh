#!/usr/bin/env bash
# Pure video-only reference oracle solver for phys-mirror-chamber-001.
set -euo pipefail

sol_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
py_bin="${VLE_PYTHON:-python3}"

"$py_bin" "$sol_dir/solve.py" \
  --video "$workspace/mirror_chamber.mp4" \
  --out "$workspace/answer.json"
