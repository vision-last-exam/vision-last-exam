#!/usr/bin/env bash
set -euo pipefail

workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"

cat <<'EOF' > "$workspace/answer.json"
{
  "frequency_cycles_per_1000px": 423.06890165902263,
  "angle_deg": 32.84426250631442
}
EOF
