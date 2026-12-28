#!/usr/bin/env bash
set -euo pipefail

workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"

cat <<'EOF' > "$workspace/answer.json"
{
  "defects": [
    [310.967, 110.276],
    [358.115, 135.89],
    [275.211, 175.564],
    [244.04, 244.9]
  ]
}
EOF
