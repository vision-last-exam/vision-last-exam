#!/bin/sh
set -eu
"${VLE_PYTHON:-python3}" "$(dirname "$0")/evaluate.py"
out=${VLE_LOG_DIR:-/logs/verifier}
test -s "$out/reward.txt"
test -s "$out/report.json"
