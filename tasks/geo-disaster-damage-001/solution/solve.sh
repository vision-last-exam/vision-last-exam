#!/usr/bin/env bash
set -euo pipefail
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"
cat <<'EOF' > "$workspace/answer.json"
{
  "damage_grades": {
    "bldg_01": "destroyed",
    "bldg_02": "minor-damage",
    "bldg_03": "no-damage",
    "bldg_04": "major-damage",
    "bldg_05": "no-damage",
    "bldg_06": "destroyed",
    "bldg_07": "major-damage",
    "bldg_08": "destroyed",
    "bldg_09": "no-damage",
    "bldg_10": "minor-damage",
    "bldg_11": "minor-damage",
    "bldg_12": "major-damage"
  }
}
EOF
