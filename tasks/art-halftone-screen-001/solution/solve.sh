#!/usr/bin/env bash
set -euo pipefail

workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"

cat <<'EOF' > "$workspace/answer.json"
{
  "frequency_cycles_per_1000px": 423.177,
  "angle_deg": 33.864
}
EOF
