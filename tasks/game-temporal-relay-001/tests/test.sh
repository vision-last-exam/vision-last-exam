#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
logs="${VLE_LOG_DIR:-/logs/verifier}"
mkdir -p "$logs"
python3 -I "$here/evaluate.py" "${VLE_WORKSPACE_DIR:-/workspace}/answer.json" "$logs"
test -s "$logs/reward.txt" && test -s "$logs/report.json"
