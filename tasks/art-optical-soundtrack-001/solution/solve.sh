#!/usr/bin/env bash
set -euo pipefail
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"
cat <<'EOF' > "$workspace/answer.json"
{
  "count": 8,
  "x_coords": [370, 501, 608, 661, 767, 846, 929, 1001]
}
EOF
