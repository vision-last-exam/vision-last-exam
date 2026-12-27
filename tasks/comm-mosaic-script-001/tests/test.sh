#!/usr/bin/env bash
set -euo pipefail
here="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
log="${VLE_LOG_DIR:-/logs/verifier}"
"${VLE_PYTHON:-python3}" "$here/evaluate.py" "${VLE_WORKSPACE_DIR:-/workspace}/answer.json" "$here/gt.json" "$log"
cat "$log/report.json"
echo "reward: $(cat "$log/reward.txt")"
