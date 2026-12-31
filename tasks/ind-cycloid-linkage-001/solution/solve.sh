#!/usr/bin/env bash
# Reference oracle for ind-cycloid-linkage-001.
set -euo pipefail

workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"

cat <<'EOF' > "$workspace/answer.json"
{
  "matches": {
    "clip_01": "curve_K",
    "clip_02": "curve_D",
    "clip_03": "curve_P",
    "clip_04": "curve_G",
    "clip_05": "curve_B",
    "clip_06": "curve_N",
    "clip_07": "curve_I",
    "clip_08": "curve_E",
    "clip_09": "curve_R",
    "clip_10": "curve_L"
  }
}
EOF
