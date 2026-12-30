#!/usr/bin/env bash
set -euo pipefail
mkdir -p "${VLE_WORKSPACE_DIR:-/workspace}"

cat <<'EOF' > ${VLE_WORKSPACE_DIR:-/workspace}/answer.json
{
  "shots": {
    "shot_01": "make",
    "shot_02": "miss",
    "shot_03": "make",
    "shot_04": "miss",
    "shot_05": "miss",
    "shot_06": "make"
  }
}
EOF
