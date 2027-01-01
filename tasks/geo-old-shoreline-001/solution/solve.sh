#!/usr/bin/env bash
# The points where the reference shorelines cross their lines.
set -euo pipefail

workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"
cat > "$workspace/answer.json" <<'JSON'
{
  "A1": [2364, 1304],
  "A2": [1429, 468],
  "B1": [1254, 1986],
  "C1": [246, 862],
  "D1": [2800, 1334],
  "D2": [1444, 1093],
  "D3": [2739, 1612]
}
JSON
