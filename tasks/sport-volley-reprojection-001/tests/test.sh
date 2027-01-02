#!/usr/bin/env bash
set -euo pipefail
tests_dir="$(cd "$(dirname "$0")" && pwd)"
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
logs="${VLE_LOG_DIR:-/logs/verifier}"
mkdir -p "$logs"
"${VLE_PYTHON:-python3}" -I -B "$tests_dir/evaluate.py" \
    "$workspace/answer.json" "$tests_dir/gt.json" "$logs/reward.txt" "$logs/report.json"
