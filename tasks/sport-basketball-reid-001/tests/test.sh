#!/usr/bin/env bash
set -euo pipefail
base="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
logs="${VLE_LOG_DIR:-/logs/verifier}"
mkdir -p "$logs"
rm -f "$logs/reward.txt" "$logs/report.json"
"${VLE_PYTHON:-python3}" "$base/evaluate.py" --gt "$base/gt.json" --pred "$workspace/answer.json" --reward "$logs/reward.txt" --report "$logs/report.json"
