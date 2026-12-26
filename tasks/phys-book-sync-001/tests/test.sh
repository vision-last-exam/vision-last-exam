#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
log="${VLE_LOG_DIR:-/logs/verifier}"
mkdir -p "$log"
python3 -I "$here/evaluate.py" "${VLE_WORKSPACE_DIR:-/workspace}/answer.json" "$log"
test -s "$log/reward.txt" && test -s "$log/report.json"
