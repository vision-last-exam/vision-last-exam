#!/bin/bash
set -eu
log=${VLE_LOG_DIR:-/logs/verifier}
mkdir -p "$log"
python3 "$(dirname "$0")/evaluate.py" "${VLE_WORKSPACE_DIR:-/workspace}/answer.txt" "$log"
test -s "$log/reward.txt" && test -s "$log/report.json"
