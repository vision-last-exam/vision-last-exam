#!/usr/bin/env bash
set -euo pipefail
tests_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
logs="${VLE_LOG_DIR:-/logs/verifier}"
pred="${VLE_PRED_FILE:-$workspace/answer.json}"
if [[ ! -f "$pred" && -z "${VLE_PRED_FILE:-}" && -z "${VLE_WORKSPACE_DIR:-}" && -f /logs/artifacts/answer.json ]]; then
    pred=/logs/artifacts/answer.json
fi
mkdir -p "$logs"
rm -f "$logs/reward.txt" "$logs/report.json"
"${VLE_PYTHON:-python3}" -I -B "$tests_dir/evaluate.py" \
    --gt "$tests_dir/gt.json" --pred "$pred" \
    --reward "$logs/reward.txt" --report "$logs/report.json"
echo "reward: $(cat "$logs/reward.txt")"
