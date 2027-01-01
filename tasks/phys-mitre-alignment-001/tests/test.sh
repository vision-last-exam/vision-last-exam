#!/usr/bin/env bash
set -euo pipefail
here=$(cd -- "$(dirname -- "$0")" && pwd)
ws="${VLE_WORKSPACE_DIR:-/workspace}"
logs="${VLE_LOG_DIR:-/logs/verifier}"
mkdir -p "$logs"
"${VLE_PYTHON:-python3}" "$here/evaluate.py" "$ws/answer.json" "$logs"
test -s "$logs/reward.txt" && test -s "$logs/report.json"
