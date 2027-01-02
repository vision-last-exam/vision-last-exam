#!/usr/bin/env bash
set -euo pipefail
log="${VLE_LOG_DIR:-/logs/verifier}"
mkdir -p "$log"
exec "${VLE_PYTHON:-python3}" -I "$(dirname "$0")/evaluate.py" \
  "${VLE_WORKSPACE_DIR:-/workspace}/answer.json" "$log/reward.txt" "$log/report.json"
