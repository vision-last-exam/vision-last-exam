#!/bin/sh
set -eu
export VLE_LOG_DIR="${VLE_LOG_DIR:-/logs/verifier}"
mkdir -p "$VLE_LOG_DIR"
"${VLE_PYTHON:-python3}" "$(dirname "$0")/evaluate.py"
test -s "$VLE_LOG_DIR/reward.txt"
test -s "$VLE_LOG_DIR/report.json"
