#!/usr/bin/env bash
set -euo pipefail
WORKSPACE_DIR="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "${WORKSPACE_DIR}"
cat <<'EOF' > "${WORKSPACE_DIR}/answer.json"
{
  "matches": {
    "clip_01": "cand_C",
    "clip_02": "cand_I",
    "clip_03": "cand_M",
    "clip_04": "cand_B",
    "clip_05": "cand_P",
    "clip_06": "cand_N",
    "clip_07": "cand_K",
    "clip_08": "cand_A",
    "clip_09": "cand_E",
    "clip_10": "cand_O"
  }
}
EOF
