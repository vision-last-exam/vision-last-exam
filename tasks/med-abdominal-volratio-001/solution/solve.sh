#!/usr/bin/env bash
set -euo pipefail
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"
cat > "$workspace/answer.json" <<'EOF'
{
  "ranked_cases": [
    "case_12",
    "case_03",
    "case_07",
    "case_13",
    "case_16",
    "case_09",
    "case_05",
    "case_10",
    "case_01",
    "case_02",
    "case_04",
    "case_08",
    "case_06",
    "case_14",
    "case_11",
    "case_15"
  ]
}
EOF
