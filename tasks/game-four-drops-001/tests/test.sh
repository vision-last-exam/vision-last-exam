#!/bin/sh
set -eu
logs=${VLE_LOG_DIR:-/logs/verifier}
mkdir -p "$logs"
"${VLE_PYTHON:-python3}" "$(dirname "$0")/evaluate.py" \
    "${VLE_WORKSPACE_DIR:-/workspace}/answer.json" "$logs/reward.txt" "$logs/report.json"
