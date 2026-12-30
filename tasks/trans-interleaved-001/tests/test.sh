#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
logs="${VLE_LOG_DIR:-/logs/verifier}"
mkdir -p "$logs"
"${VLE_PYTHON:-python3}" -I "$here/evaluate.py" "${VLE_WORKSPACE_DIR:-/workspace}" "$logs"
test -s "$logs/reward.txt" && test -s "$logs/report.json" || exit 2
