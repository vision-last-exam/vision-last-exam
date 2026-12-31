#!/bin/sh
set -eu
log=${VLE_LOG_DIR:-/logs/verifier}
mkdir -p "$log"
"${VLE_PYTHON:-python3}" "$(dirname "$0")/evaluate.py" \
  "${VLE_WORKSPACE_DIR:-/workspace}/answer.json" "$log/reward.txt" "$log/report.json"
