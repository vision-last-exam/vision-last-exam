#!/usr/bin/env bash
set -euo pipefail
root="$(dirname "$0")"; ws="${VLE_WORKSPACE_DIR:-/workspace}"; log="${VLE_LOG_DIR:-/logs/verifier}"; mkdir -p "$log"
python3 "$root/evaluate.py" --gt "$root/gt.json" --pred "$ws/answer.json" --reward "$log/reward.txt" --report "$log/report.json"
echo "reward: $(cat "$log/reward.txt")"
