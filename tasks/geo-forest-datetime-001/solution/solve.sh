#!/usr/bin/env bash
set -euo pipefail

workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"

cat <<'EOF' > "$workspace/answer.json"
{
  "month": 5,
  "solar_time": "11:42",
  "continent": "Europe",
  "country": "Finland",
  "latitude": 61.8477,
  "longitude": 24.295
}
EOF
