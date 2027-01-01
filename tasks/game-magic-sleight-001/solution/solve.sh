#!/usr/bin/env bash
set -euo pipefail
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"
cat <<'EOF' > "$workspace/answer.json"
{
  "clips": {
    "clip_01": "retained",
    "clip_02": "retained",
    "clip_03": "transferred",
    "clip_04": "retained",
    "clip_05": "retained",
    "clip_06": "transferred",
    "clip_07": "transferred",
    "clip_08": "retained",
    "clip_09": "transferred",
    "clip_10": "transferred"
  }
}
EOF
