#!/usr/bin/env bash
set -euo pipefail

WS_DIR="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$WS_DIR"

cat <<'EOF' > "$WS_DIR/answer.json"
{
  "kiriezu_01": "modern_I",
  "kiriezu_02": "modern_F",
  "kiriezu_03": "modern_G",
  "kiriezu_04": "modern_C",
  "kiriezu_05": "modern_J",
  "kiriezu_06": "modern_B",
  "kiriezu_07": "modern_D",
  "kiriezu_08": "modern_A",
  "kiriezu_09": "modern_H",
  "kiriezu_10": "modern_E"
}
EOF
