#!/usr/bin/env bash
set -euo pipefail

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
verifier_dir="${VLE_VERIFIER_DIR:-/logs/verifier}"

mkdir -p "$verifier_dir"
python3 "$script_dir/evaluate.py" \
  --gt "$script_dir/gt.json" \
  --pred "$workspace/answer.json" \
  --reward "$verifier_dir/reward.txt" \
  --report "$verifier_dir/report.json"
