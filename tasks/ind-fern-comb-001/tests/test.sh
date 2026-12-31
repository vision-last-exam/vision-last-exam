#!/bin/sh
set -eu
out="${VLE_LOG_DIR:-/logs/verifier}"
"${VLE_PYTHON:-python3}" -B "$(dirname "$0")/evaluate.py" "${VLE_WORKSPACE_DIR:-/workspace}" "$out"
test -s "$out/reward.txt" && test -s "$out/report.json"
