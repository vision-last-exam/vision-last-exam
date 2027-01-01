#!/usr/bin/env bash
set -euo pipefail

workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"

cat <<'EOF' > "$workspace/answer.json"
{
  "predictions": {
    "case_01": "eruptive_NE",
    "case_02": "eruptive_NE",
    "case_03": "eruptive_NW",
    "case_04": "eruptive_SW",
    "case_05": "eruptive_NW",
    "case_06": "confined",
    "case_07": "eruptive_SE",
    "case_08": "confined",
    "case_09": "eruptive_SE",
    "case_10": "eruptive_SW",
    "case_11": "confined",
    "case_12": "confined",
    "case_13": "eruptive_SW",
    "case_14": "eruptive_NW",
    "case_15": "eruptive_SE"
  }
}
EOF
