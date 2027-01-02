#!/usr/bin/env bash
set -euo pipefail
here="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
log="${VLE_LOG_DIR:-/logs/verifier}"
"${VLE_PYTHON:-python3}" -I "$here/evaluate.py" "${VLE_WORKSPACE_DIR:-/workspace}" "$log"
test -s "$log/reward.txt" && test -s "$log/report.json"
