#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
logs="${VLE_LOG_DIR:-/logs/verifier}"
mkdir -p "$logs"
"${VLE_PYTHON:-python3}" -B "$here/evaluate.py" \
  --gt "$here/gt.json" --pred "${VLE_WORKSPACE_DIR:-/workspace}/answer.json" \
  --report "$logs/report.json" --reward "$logs/reward.txt"
