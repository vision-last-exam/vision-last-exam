#!/bin/bash
set -eu
"${VLE_PYTHON:-python3}" "$(dirname "$0")/evaluate.py"
test -s "${VLE_LOG_DIR:-/logs/verifier}/reward.txt"
test -s "${VLE_LOG_DIR:-/logs/verifier}/report.json"
