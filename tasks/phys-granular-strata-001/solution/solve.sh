#!/usr/bin/env bash
# Reference oracle for phys-granular-strata-001.
set -euo pipefail

workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"

cat <<'EOF' > "$workspace/answer.json"
{
  "matches": {
    "clip_01": "section_M",
    "clip_02": "section_D",
    "clip_03": "section_Q",
    "clip_04": "section_G",
    "clip_05": "section_B",
    "clip_06": "section_O",
    "clip_07": "section_I",
    "clip_08": "section_E",
    "clip_09": "section_R",
    "clip_10": "section_K"
  }
}
EOF
