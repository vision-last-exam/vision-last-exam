#!/usr/bin/env bash
set -euo pipefail
here="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
ws="${VLE_WORKSPACE_DIR:-/workspace}"
logs="${VLE_LOG_DIR:-/logs/verifier}"
file="${VLE_PRED_FILE:-$ws/answer.json}"
if [[ -z "${VLE_PRED_FILE:-}" && ! -f "$file" && -f /logs/artifacts/answer.json ]]; then
    file=/logs/artifacts/answer.json
fi
mkdir -p "$logs"
if [[ -L "$file" || ! -f "$file" ]]; then
    printf '0\n' > "$logs/reward.txt"
    printf '{"reward":0,"invalid":true}\n' > "$logs/report.json"
    cat "$logs/report.json"
    exit 0
fi
"${VLE_PYTHON:-python3}" -I -B "$here/evaluate.py" --pred "$file" --gt "$here/gt.json" \
    --reward "$logs/reward.txt" --report "$logs/report.json"
cat "$logs/report.json"
