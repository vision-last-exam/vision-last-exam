#!/usr/bin/env bash
set -euo pipefail

WORKSPACE_DIR="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$WORKSPACE_DIR"

cat <<'EOF' > "$WORKSPACE_DIR/answer.json"
{
  "fence_01": "slice_W",
  "fence_02": "slice_Q",
  "fence_03": "slice_T",
  "fence_04": "slice_P",
  "fence_05": "slice_S",
  "fence_06": "slice_K",
  "fence_07": "slice_G",
  "fence_08": "slice_B",
  "fence_09": "slice_V",
  "fence_10": "slice_U",
  "fence_11": "slice_O",
  "fence_12": "slice_H"
}
EOF
