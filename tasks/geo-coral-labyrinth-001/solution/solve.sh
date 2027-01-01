#!/usr/bin/env bash
# Reference oracle for geo-coral-labyrinth-001.
set -euo pipefail

workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"

cat <<'EOF' > "$workspace/answer.json"
{
  "matches": {
    "clip_01": "section_M",
    "clip_02": "section_D",
    "clip_03": "section_O",
    "clip_04": "section_I",
    "clip_05": "section_B",
    "clip_06": "section_K",
    "clip_07": "section_R",
    "clip_08": "section_E",
    "clip_09": "section_P",
    "clip_10": "section_G"
  }
}
EOF
