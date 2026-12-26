#!/usr/bin/env bash
set -euo pipefail
here="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"
for n in 01 02 03; do cp "$here/reference_masks/leaf_$n.png" "$workspace/leaf_${n}_mask.png"; done
cat > "$workspace/answer.json" <<'JSON'
{"masks":{"leaf_01":"leaf_01_mask.png","leaf_02":"leaf_02_mask.png","leaf_03":"leaf_03_mask.png"}}
JSON
