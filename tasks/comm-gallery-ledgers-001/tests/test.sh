#!/bin/sh
set -eu
log="${VLE_LOG_DIR:-/logs/verifier}"
"${VLE_PYTHON:-python3}" "$(dirname "$0")/evaluate.py" "${VLE_WORKSPACE_DIR:-/workspace}" "$log"
test -s "$log/reward.txt"
test -s "$log/report.json"
