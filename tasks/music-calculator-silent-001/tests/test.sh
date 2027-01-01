#!/bin/bash
set -eu
tests_dir="$(cd "$(dirname "$0")" && pwd)"
ws="${VLE_WORKSPACE_DIR:-/workspace}"
log="${VLE_LOG_DIR:-/logs/verifier}"
py_bin="${VLE_PYTHON:-python3}"

mkdir -p "$log"
rm -f "$log/reward.txt" "$log/report.json"

"$py_bin" "$tests_dir/evaluate.py"   --gt "$tests_dir/gt.json"   --pred "$ws/answer.json"   --reward "$log/reward.txt"   --report "$log/report.json"

test -s "$log/reward.txt"
test -s "$log/report.json"
