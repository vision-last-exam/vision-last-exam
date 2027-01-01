#!/usr/bin/env bash
set -euo pipefail
base="$(cd "$(dirname "$0")" && pwd)"
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
logs="${VLE_LOG_DIR:-/logs/verifier}"
mkdir -p "$logs"
rm -f "$logs/reward.txt" "$logs/report.json"
python3 -I "$base/evaluate.py" --gt "$base/gt.json" --pred "$workspace/answer.json" \
  --report "$logs/report.json" --reward "$logs/reward.txt"
