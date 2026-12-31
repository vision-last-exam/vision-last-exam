#!/usr/bin/env bash
# Reference answer. authoring/solve_from_images.py derives it from the images.
set -euo pipefail
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"
cat > "$workspace/answer.json" <<'EOF'
{
  "angles_deg": {
    "mix_01": 53.96,
    "mix_02": 21.75,
    "mix_03": 40.88,
    "mix_04": 47.43,
    "mix_05": 55.07,
    "mix_06": 48.56,
    "mix_07": 51.03,
    "mix_08": 25.37,
    "mix_09": 59.65,
    "mix_10": 59.93,
    "mix_11": 9.39,
    "mix_12": 59.92,
    "mix_13": 30.91,
    "mix_14": 24.06,
    "mix_15": 52.38,
    "mix_16": 45.02
  }
}
EOF
