#!/usr/bin/env bash
set -euo pipefail

WORKSPACE_DIR="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$WORKSPACE_DIR"

cat > "$WORKSPACE_DIR/answer.json" <<'EOF'
{
  "wrist_to_exo": {
    "wrist_01": "exo_G",
    "wrist_02": "exo_F",
    "wrist_03": "exo_E",
    "wrist_04": "exo_P",
    "wrist_05": "exo_N",
    "wrist_06": "exo_M",
    "wrist_07": "exo_A",
    "wrist_08": "exo_B",
    "wrist_09": "exo_L",
    "wrist_10": "exo_C",
    "wrist_11": "exo_O",
    "wrist_12": "exo_D"
  },
  "exo_offset_sec": {
    "wrist_01": 1.92,
    "wrist_02": 0.84,
    "wrist_03": 0.28,
    "wrist_04": 1.36,
    "wrist_05": 4.64,
    "wrist_06": 5.2,
    "wrist_07": 6.28,
    "wrist_08": 2.48,
    "wrist_09": 3.0,
    "wrist_10": 4.12,
    "wrist_11": 5.76,
    "wrist_12": 3.56
  }
}
EOF
