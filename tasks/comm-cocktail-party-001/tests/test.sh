#!/usr/bin/env bash
set -euo pipefail
here="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
log_dir="${VLE_LOG_DIR:-/logs/verifier}"
mkdir -p "$log_dir"
"${VLE_PYTHON:-python3}" -I -B "$here/evaluate.py" \
  --pred "$workspace/answer.json" --gt "$here/gt.json" \
  --reward "$log_dir/reward.txt" --report "$log_dir/report.json"
