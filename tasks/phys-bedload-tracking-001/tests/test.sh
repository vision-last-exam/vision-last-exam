#!/usr/bin/env bash
set -euo pipefail

workspace="${VLE_WORKSPACE_DIR:-/workspace}"
tests_dir="$(cd "$(dirname "$0")" && pwd)"
logs_dir="${VLE_LOGS_DIR:-/logs/verifier}"
mkdir -p "$logs_dir"

python3 "$tests_dir/evaluate.py" \
  --gt "$tests_dir/gt.json" \
  --pred "$workspace/answer.json" \
  --reward "$logs_dir/reward.txt" \
  --report "$logs_dir/report.json"
