#!/usr/bin/env bash
# Reference oracle for phys-coronal-arcade-001.
set -euo pipefail

workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"

cat <<'EOF' > "$workspace/answer.json"
{
  "matches": {
    "clip_01": "cand_D",
    "clip_02": "cand_G",
    "clip_03": "cand_K",
    "clip_04": "cand_P",
    "clip_05": "cand_N",
    "clip_06": "cand_B",
    "clip_07": "cand_I",
    "clip_08": "cand_F",
    "clip_09": "cand_R",
    "clip_10": "cand_L"
  }
}
EOF
