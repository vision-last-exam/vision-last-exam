#!/usr/bin/env bash
set -eu
here="$(cd -- "$(dirname -- "$0")" && pwd)"
logs="${VLE_LOG_DIR:-/logs/verifier}"
mkdir -p "$logs"
"${VLE_PYTHON:-python3}" -I "$here/evaluate.py" "$here/gt.json" \
    "${VLE_WORKSPACE_DIR:-/workspace}/answer.json" "$logs/reward.txt" "$logs/report.json"
