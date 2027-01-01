#!/usr/bin/env bash
set -euo pipefail
here="$(cd -- "$(dirname -- "$0")" && pwd)"
logs="${VLE_LOG_DIR:-/logs/verifier}"
mkdir -p "$logs"
"${VLE_PYTHON:-python3}" "$here/evaluate.py" "${VLE_WORKSPACE_DIR:-/workspace}/answer.json" "$logs/report.json" "$logs/reward.txt"
