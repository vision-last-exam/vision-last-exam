#!/usr/bin/env bash
set -euo pipefail
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"
cat <<'EOF' > "$workspace/answer.json"
{
  "attributions": {
    "plate_01": "forgery",
    "plate_02": "authentic",
    "plate_03": "authentic",
    "plate_04": "authentic",
    "plate_05": "forgery",
    "plate_06": "forgery",
    "plate_07": "authentic",
    "plate_08": "forgery",
    "plate_09": "authentic",
    "plate_10": "authentic",
    "plate_11": "forgery",
    "plate_12": "forgery",
    "plate_13": "authentic",
    "plate_14": "forgery",
    "plate_15": "authentic",
    "plate_16": "authentic"
  }
}
EOF
