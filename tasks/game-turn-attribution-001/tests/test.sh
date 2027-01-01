#!/usr/bin/env bash
set -euo pipefail
log="${VLE_LOG_DIR:-/logs/verifier}"
mkdir -p "$log"
rm -f "$log/reward.txt" "$log/report.json"
"${VLE_PYTHON:-python3}" "$(dirname "$0")/evaluate.py" "${VLE_WORKSPACE_DIR:-/workspace}/answer.json" "$log" || exit 2
