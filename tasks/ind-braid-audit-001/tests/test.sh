#!/usr/bin/env bash
set -euo pipefail
here="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
logs="${VLE_LOG_DIR:-/logs/verifier}"
mkdir -p "$logs"
rm -f "$logs/reward.txt" "$logs/report.json"
"${VLE_PYTHON:-python3}" "$here/evaluate.py" "$here/gt.json" \
  "${VLE_WORKSPACE_DIR:-/workspace}/answer.json" "$logs/reward.txt" "$logs/report.json"
