#!/usr/bin/env bash
set -euo pipefail
"${VLE_PYTHON:-python3}" "$(dirname "$0")/evaluate.py" "${VLE_WORKSPACE_DIR:-/workspace}" "${VLE_LOG_DIR:-/logs/verifier}"
test -s "${VLE_LOG_DIR:-/logs/verifier}/reward.txt"
test -s "${VLE_LOG_DIR:-/logs/verifier}/report.json"
