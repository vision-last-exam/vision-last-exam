#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ws="${VLE_WORKSPACE_DIR:-/workspace}"
logs="${VLE_LOG_DIR:-/logs/verifier}"
mkdir -p "$logs"
"${VLE_PYTHON:-python3}" -I -B "$here/evaluate.py" "$ws/answer.json" "$logs/report.json" "$logs/reward.txt"
