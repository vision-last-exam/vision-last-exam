#!/usr/bin/env bash
# Reference oracle for geo-volcanic-contour-001.
set -euo pipefail

workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"

cat <<'EOF' > "$workspace/answer.json"
{
  "matches": {
    "clip_01": "contour_M",
    "clip_02": "contour_E",
    "clip_03": "contour_Q",
    "clip_04": "contour_H",
    "clip_05": "contour_B",
    "clip_06": "contour_O",
    "clip_07": "contour_K",
    "clip_08": "contour_D",
    "clip_09": "contour_F",
    "clip_10": "contour_N"
  }
}
EOF
