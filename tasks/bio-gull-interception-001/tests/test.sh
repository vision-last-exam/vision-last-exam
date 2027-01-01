#!/usr/bin/env bash
set -eu
here="$(cd "$(dirname "$0")" && pwd)"
"${VLE_PYTHON:-python3}" "$here/evaluate.py" "${VLE_WORKSPACE_DIR:-/workspace}/answer.json" "${VLE_LOG_DIR:-/logs/verifier}"
logs="${VLE_LOG_DIR:-/logs/verifier}"
test -s "$logs/reward.txt" && test -s "$logs/report.json"
