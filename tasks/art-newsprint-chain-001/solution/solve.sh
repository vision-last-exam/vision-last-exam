#!/usr/bin/env bash
set -euo pipefail

workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"

cat <<'EOF' > "$workspace/answer.json"
{
  "chains": [
    ["R01", "R04"],
    ["R08", "R11"],
    ["R10", "R19"],
    ["R13", "R07"],
    ["R16", "R29"],
    ["R27", "R09"],
    ["R28", "R26"]
  ]
}
EOF