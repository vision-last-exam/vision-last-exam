#!/usr/bin/env bash
set -euo pipefail
here="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
logs="${VLE_LOG_DIR:-/logs/verifier}"
mkdir -p "$logs"
exec "${VLE_PYTHON:-python3}" -I "$here/evaluate.py" \
    "${VLE_WORKSPACE_DIR:-/workspace}/answer.json" "$logs/reward.txt" "$logs/report.json"
