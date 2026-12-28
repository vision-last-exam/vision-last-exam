#!/bin/sh
set -eu
"${VLE_PYTHON:-python3}" -B "$(dirname "$0")/evaluate.py"
logs="${VLE_LOG_DIR:-/logs/verifier}"
test -s "$logs/reward.txt" && test -s "$logs/report.json"
