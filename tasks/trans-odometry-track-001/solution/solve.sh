#!/usr/bin/env bash
set -euo pipefail
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"
cat > "$workspace/answer.json" <<'EOF'
{
  "matches": {
    "drive_01": {
      "map_id": "map_07"
    },
    "drive_02": {
      "map_id": "map_08"
    },
    "drive_03": {
      "map_id": "map_06"
    }
  }
}
EOF
