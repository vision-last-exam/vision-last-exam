#!/usr/bin/env bash
set -euo pipefail
tests_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
logs="${VLE_LOG_DIR:-/logs/verifier}"
mkdir -p "$logs"
"${VLE_PYTHON:-python3}" -I "$tests_dir/evaluate.py" "$tests_dir/gt.json" \
    "$workspace/answer.json" "$logs/reward.txt" "$logs/report.json"
