#!/usr/bin/env bash
set -euo pipefail
logs="${VLE_LOG_DIR:-/logs/verifier}"
mkdir -p "$logs"
rm -f "$logs/reward.txt" "$logs/report.json"
"${VLE_PYTHON:-python3}" "$(dirname "$0")/evaluate.py" \
  "${VLE_WORKSPACE_DIR:-/workspace}/answer.json" "$logs"
