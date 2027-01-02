#!/bin/bash
set -eu
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
log="${VLE_LOG_DIR:-/logs/verifier}"
py="${VLE_PYTHON:-python3}"
mkdir -p "$log"
"$py" "$(dirname "$0")/evaluate.py" "$workspace/answer.json" "$log"
test -s "$log/reward.txt"
test -s "$log/report.json"
