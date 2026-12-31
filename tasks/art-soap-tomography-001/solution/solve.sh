#!/usr/bin/env bash
set -euo pipefail
WORKSPACE_DIR="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "${WORKSPACE_DIR}"
cat <<'EOF' > "${WORKSPACE_DIR}/answer.json"
{
  "matches": {
    "clip_01": "bar_R",
    "clip_02": "bar_F",
    "clip_03": "bar_B",
    "clip_04": "bar_M",
    "clip_05": "bar_I",
    "clip_06": "bar_A",
    "clip_07": "bar_E",
    "clip_08": "bar_G",
    "clip_09": "bar_K",
    "clip_10": "bar_C"
  }
}
EOF
