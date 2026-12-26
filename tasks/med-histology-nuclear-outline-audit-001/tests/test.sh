#!/usr/bin/env bash
set -euo pipefail
t="$(cd "$(dirname "$0")" && pwd)"
w="${VLE_WORKSPACE_DIR:-/workspace}"
l="${VLE_LOG_DIR:-/logs/verifier}"
mkdir -p "$l"
rm -f "$l/reward.txt" "$l/report.json"
"${VLE_PYTHON:-python3}" "$t/evaluate.py" --gt "$t/gt.json" --pred "$w/answer.json" --reward "$l/reward.txt" --report "$l/report.json"
