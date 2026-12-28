#!/usr/bin/env bash
# Oracle reference solution for med-gastric-pocus-001.
set -euo pipefail

workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"

cat > "$workspace/answer.json" <<'EOF'
{
  "cases": {
    "case_01": "fasted",
    "case_02": "fasted",
    "case_03": "clear_fluid",
    "case_04": "fasted",
    "case_05": "clear_fluid",
    "case_06": "clear_fluid",
    "case_07": "solid_meal",
    "case_08": "clear_fluid",
    "case_09": "fasted",
    "case_10": "clear_fluid",
    "case_11": "clear_fluid",
    "case_12": "solid_meal",
    "case_13": "fasted",
    "case_14": "solid_meal",
    "case_15": "solid_meal"
  }
}
EOF
