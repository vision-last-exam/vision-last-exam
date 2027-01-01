#!/usr/bin/env bash
set -eu
"${VLE_PYTHON:-python3}" "$(dirname "$0")/evaluate.py"
log_dir="${VLE_LOG_DIR:-/logs/verifier}"
test -s "$log_dir/reward.txt"
test -s "$log_dir/report.json"
