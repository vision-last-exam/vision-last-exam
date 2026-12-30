#!/bin/sh
set -eu
"${VLE_PYTHON:-python3}" "$(dirname "$0")/evaluate.py"
test -f "${VLE_LOG_DIR:-/logs/verifier}/reward.txt"
test -f "${VLE_LOG_DIR:-/logs/verifier}/report.json"
