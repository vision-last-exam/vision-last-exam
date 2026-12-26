#!/usr/bin/env bash
set -euo pipefail
tests_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
log_dir="${VLE_LOG_DIR:-/logs/verifier}"
mkdir -p "$log_dir"
rm -f "$log_dir/reward.txt" "$log_dir/report.json"
"${VLE_PYTHON:-python3}" -I "$tests_dir/evaluate.py" \
  "$tests_dir/gt.json" "$workspace/answer.json" "$log_dir/reward.txt" "$log_dir/report.json"
