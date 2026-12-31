#!/usr/bin/env bash
set -euo pipefail
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"
cat > "$workspace/answer.json" <<'EOF'
{
  "mapping": {
    "rao_01": "lao_H",
    "rao_02": "lao_E",
    "rao_03": "lao_G",
    "rao_04": "lao_A",
    "rao_05": "lao_I",
    "rao_06": "lao_C",
    "rao_07": "lao_F",
    "rao_08": "lao_B",
    "rao_09": "lao_J",
    "rao_10": "lao_D"
  }
}
EOF
