#!/usr/bin/env bash
set -euo pipefail
here="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
out="${VLE_LOG_DIR:-/logs/verifier}"
mkdir -p "$out"
exec "${VLE_PYTHON:-python3}" -I "$here/evaluate.py" \
    "${VLE_WORKSPACE_DIR:-/workspace}/answer.json" "$out/reward.txt" "$out/report.json"
