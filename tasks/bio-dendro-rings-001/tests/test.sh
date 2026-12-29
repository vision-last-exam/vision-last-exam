#!/bin/bash
set -eu
ws="${VLE_WORKSPACE_DIR:-/workspace}"
log="${VLE_LOG_DIR:-/logs/verifier}"
mkdir -p "$log"
python3 "$(dirname "$0")/evaluate.py" "$ws/answer.json" "$log"
test -s "$log/reward.txt"
test -s "$log/report.json"
