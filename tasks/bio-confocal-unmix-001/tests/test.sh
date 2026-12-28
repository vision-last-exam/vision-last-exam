#!/bin/sh
set -eu
logs="${VLE_LOG_DIR:-/logs/verifier}"
"${VLE_PYTHON:-python3}" -B "$(dirname "$0")/evaluate.py" \
    "${VLE_WORKSPACE_DIR:-/workspace}" "$logs"
test -s "$logs/reward.txt"
test -s "$logs/report.json"
