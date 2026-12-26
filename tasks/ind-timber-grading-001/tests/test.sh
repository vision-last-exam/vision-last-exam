#!/usr/bin/env bash
set -euo pipefail
here="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
logs="${VLE_LOG_DIR:-/logs/verifier}"
pred="${VLE_PRED_FILE:-${VLE_WORKSPACE_DIR:-/workspace}/answer.json}"
if [[ ! -f "$pred" && -z "${VLE_PRED_FILE:-}" && -f /logs/artifacts/answer.json ]]; then
    pred=/logs/artifacts/answer.json
fi
mkdir -p "$logs"
rm -f "$logs/reward.txt" "$logs/report.json"
"${VLE_PYTHON:-python3}" -I "$here/evaluate.py" --gt "$here/gt.json" --pred "$pred" \
    --reward "$logs/reward.txt" --report "$logs/report.json"
