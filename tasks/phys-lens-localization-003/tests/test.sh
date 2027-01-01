#!/usr/bin/env bash
set -euo pipefail
base="$(dirname -- "$0")"
work="${VLE_WORKSPACE_DIR:-/workspace}"
logs="${VLE_LOG_DIR:-/logs/verifier}"
"${VLE_PYTHON:-python3}" -I -B "$base/evaluate.py" --pred "$work/answer.json" \
  --gt "$base/expected.json" --report "$logs/report.json" --reward "$logs/reward.txt"
test -s "$logs/reward.txt"
test -s "$logs/report.json"
