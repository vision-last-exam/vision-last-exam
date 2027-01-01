#!/bin/bash
set -eu
log="${VLE_LOG_DIR:-/logs/verifier}"
mkdir -p "$log"
exec "${VLE_PYTHON:-python3}" -I -B "$(dirname "$0")/evaluate.py" \
    "${VLE_WORKSPACE_DIR:-/workspace}/answer.json" "$log/reward.txt" "$log/report.json"
