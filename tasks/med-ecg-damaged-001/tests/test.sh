#!/usr/bin/env bash
set -euo pipefail
here="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
ws="${VLE_WORKSPACE_DIR:-/workspace}"
logs="${VLE_LOG_DIR:-/logs/verifier}"
py="${VLE_PYTHON:-python3}"
mkdir -p "$logs"
"$py" "$here/evaluate.py" "$ws/answer.json" "$here/ground_truth.json" "$logs/reward.txt" "$logs/report.json"
