#!/usr/bin/env bash
set -euo pipefail

workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"

cat <<'EOF' > "$workspace/answer.json"
{
  "defects": [
    {"x_mm": 31.0, "y_mm": 70.0, "depth_mm": 1.5},
    {"x_mm": 64.0, "y_mm": 31.0, "depth_mm": 2.5},
    {"x_mm": 102.0, "y_mm": 66.0, "depth_mm": 3.5},
    {"x_mm": 117.0, "y_mm": 23.0, "depth_mm": 5.0}
  ]
}
EOF