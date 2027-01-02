#!/bin/sh
set -eu
"${VLE_PYTHON:-python3}" "$(dirname "$0")/evaluate.py"
log=${VLE_LOG_DIR:-/logs/verifier}
test -s "$log/reward.txt" && test -s "$log/report.json"
