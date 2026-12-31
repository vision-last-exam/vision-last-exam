#!/usr/bin/env bash
set -euo pipefail

workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"
cat > "$workspace/answer.json" <<'JSON'
{
  "T01": {"x": 1121, "y": 331},
  "T02": {"x": 609, "y": 438},
  "T03": {"x": 258, "y": 458},
  "T04": {"x": 364, "y": 412},
  "T05": {"x": 736, "y": 242},
  "T06": {"x": 954, "y": 251},
  "T07": {"x": 492, "y": 583},
  "T08": {"x": 806, "y": 430}
}
JSON
