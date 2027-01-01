#!/usr/bin/env bash
set -euo pipefail
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"
cat > "$workspace/answer.json" <<'EOF'
{
  "matches": {
    "head_01": "wrist_10",
    "head_02": "wrist_07",
    "head_03": "wrist_15",
    "head_04": "wrist_05",
    "head_05": "wrist_03",
    "head_06": "wrist_09",
    "head_07": "wrist_08",
    "head_08": "wrist_02",
    "head_09": "wrist_16",
    "head_10": "wrist_14",
    "head_11": "wrist_12",
    "head_12": "wrist_11",
    "head_13": "wrist_04",
    "head_14": "wrist_13",
    "head_15": "wrist_01",
    "head_16": "wrist_06"
  }
}
EOF
