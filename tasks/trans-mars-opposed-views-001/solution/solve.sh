#!/usr/bin/env bash
set -euo pipefail
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"
cat > "$workspace/answer.json" <<'EOF'
{
  "matches": {
    "front_01": "rear_17",
    "front_02": "rear_18",
    "front_03": "rear_15",
    "front_04": "rear_06",
    "front_05": "rear_08",
    "front_06": "rear_04",
    "front_07": "rear_09",
    "front_08": "rear_12",
    "front_09": "rear_14",
    "front_10": "rear_16",
    "front_11": "rear_05",
    "front_12": "rear_02",
    "front_13": "rear_10",
    "front_14": "rear_13",
    "front_15": "rear_03",
    "front_16": "rear_07",
    "front_17": "rear_01",
    "front_18": "rear_11"
  }
}
EOF
