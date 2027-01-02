#!/bin/bash
set -eu
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
log="${VLE_LOG_DIR:-/logs/verifier}"
py="${VLE_PYTHON:-python3}"
mkdir -p "$log"
VLE_WORKSPACE_DIR="$workspace" VLE_LOG_DIR="$log" "$py" "$(dirname "$0")/evaluate.py"
test -s "$log/reward.txt"
test -s "$log/report.json"
