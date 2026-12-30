#!/usr/bin/env bash
set -euo pipefail

workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"
cat > "$workspace/answer.json" <<'JSON'
{
  "T01": {"x": 605, "y": 306},
  "T02": {"x": 625, "y": 430},
  "T03": {"x": 266, "y": 440},
  "T04": {"x": 343, "y": 421},
  "T05": {"x": 876, "y": 601},
  "T06": {"x": 663, "y": 408},
  "T07": {"x": 493, "y": 564},
  "T08": {"x": 785, "y": 408}
}
JSON
