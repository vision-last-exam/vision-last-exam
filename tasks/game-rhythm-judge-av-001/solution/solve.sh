#!/usr/bin/env bash
set -euo pipefail
WORKSPACE_DIR="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "${WORKSPACE_DIR}"
cat <<'EOF' > "${WORKSPACE_DIR}/answer.json"
{
  "judgments": {
    "clip_01": "all_good",
    "clip_02": "all_good",
    "clip_03": "all_good",
    "clip_04": "has_ok",
    "clip_05": "has_ok",
    "clip_06": "all_good",
    "clip_07": "has_ok",
    "clip_08": "has_ok",
    "clip_09": "has_ok",
    "clip_10": "all_good"
  }
}
EOF
