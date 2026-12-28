#!/usr/bin/env bash
set -euo pipefail
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"
cat <<'EOF' > "$workspace/answer.json"
{
  "count": 11,
  "centers": [
    [57, 432], [278, 436], [523, 539], [812, 485], [1074, 482],
    [1360, 543], [1663, 433], [1950, 407], [2255, 422], [2550, 350], [2802, 254]
  ]
}
EOF
