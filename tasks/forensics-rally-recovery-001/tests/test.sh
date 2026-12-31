#!/usr/bin/env bash
set -euo pipefail
# evaluate.py writes reward.txt and report.json under VLE_LOG_DIR.
dir="$(cd -- "$(dirname -- "$0")" && pwd)"
exec "${VLE_PYTHON:-python3}" -I -B "$dir/evaluate.py" "${VLE_WORKSPACE_DIR:-/workspace}" "${VLE_LOG_DIR:-/logs/verifier}"
