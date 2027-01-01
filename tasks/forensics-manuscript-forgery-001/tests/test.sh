#!/usr/bin/env bash
set -euo pipefail

workspace="${VLE_WORKSPACE_DIR:-/workspace}"
log_dir="${VLE_LOG_DIR:-/logs/verifier}"
py="${VLE_PYTHON:-python3}"

mkdir -p "$log_dir"
"$py" "$(dirname "$0")/evaluate.py" "$workspace/answer.json" "$(dirname "$0")/gt.json" "$log_dir/reward.txt" "$log_dir/report.json"

# Explicit verification of canonical Harbor output paths (/logs/verifier/reward.txt and /logs/verifier/report.json)
test -s "$log_dir/reward.txt"
test -s "$log_dir/report.json"
