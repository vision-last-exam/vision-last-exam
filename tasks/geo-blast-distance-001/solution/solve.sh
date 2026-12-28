#!/usr/bin/env bash
set -euo pipefail

workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"

cat <<'EOF' > "$workspace/answer.json"
{
  "distances_m": {
    "clip_1": 326.4,
    "clip_2": 4335.0,
    "clip_3": 102.0,
    "clip_4": 1995.8,
    "clip_5": 5426.4
  }
}
EOF
