#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
"${VLE_PYTHON:-python3}" -I "$here/evaluate.py" "${VLE_WORKSPACE_DIR:-/workspace}" "${VLE_LOG_DIR:-/logs/verifier}"
test -s "${VLE_LOG_DIR:-/logs/verifier}/reward.txt"
test -s "${VLE_LOG_DIR:-/logs/verifier}/report.json"
