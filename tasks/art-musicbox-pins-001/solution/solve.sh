#!/usr/bin/env bash
set -euo pipefail
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"
cat <<'EOF' > "$workspace/answer.json"
{
  "count": 7,
  "centers": [[344, 155], [563, 93], [513, 170], [838, 141], [707, 226], [477, 278], [231, 254]]
}
EOF
