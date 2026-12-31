#!/usr/bin/env bash
set -euo pipefail

WORKSPACE_DIR="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$WORKSPACE_DIR"

cat <<'EOF' > "$WORKSPACE_DIR/answer.json"
{
  "ordered_ids": [
    "obs_06",
    "obs_05",
    "obs_12",
    "obs_10",
    "obs_04",
    "obs_03",
    "obs_08",
    "obs_01",
    "obs_02",
    "obs_09",
    "obs_07",
    "obs_11"
  ]
}
EOF
