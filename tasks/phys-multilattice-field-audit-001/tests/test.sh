#!/usr/bin/env bash
set -euo pipefail
dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
logs="${VLE_LOG_DIR:-/logs/verifier}"
mkdir -p "$logs"
rm -f "$logs/reward.txt" "$logs/report.json"
python3 "$dir/evaluate.py" --gt "$dir/gt.json" --pred "$workspace/answer.json" --reward "$logs/reward.txt" --report "$logs/report.json" > "$logs/judge.log"
cat "$logs/judge.log"
echo "reward: $(cat "$logs/reward.txt")"
