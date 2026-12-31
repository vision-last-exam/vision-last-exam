#!/usr/bin/env bash
set -euo pipefail
dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
logs="${VLE_LOG_DIR:-/logs/verifier}"
mkdir -p "$logs"
"${VLE_PYTHON:-python3}" -I -B "$dir/evaluate.py" \
  "${VLE_WORKSPACE_DIR:-/workspace}/answer.json" "$logs/reward.txt" "$logs/report.json"
