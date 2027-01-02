#!/usr/bin/env bash
set -euo pipefail
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
log_dir="${VLE_LOG_DIR:-/logs/verifier}"
tests_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
mkdir -p "$log_dir"
"${VLE_PYTHON:-python3}" -I "$tests_dir/evaluate.py" \
  "$workspace/answer.json" "$log_dir/reward.txt" "$log_dir/report.json"
cat "$log_dir/report.json"
