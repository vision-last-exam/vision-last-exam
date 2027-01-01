#!/usr/bin/env bash
set -euo pipefail
tests_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
logs="${VLE_LOG_DIR:-/logs/verifier}"
"${VLE_PYTHON:-python3}" "$tests_dir/evaluate.py" "${VLE_WORKSPACE_DIR:-/workspace}/answer.json" "$logs"
test -s "$logs/reward.txt"
test -s "$logs/report.json"
