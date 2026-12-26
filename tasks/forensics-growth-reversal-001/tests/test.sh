#!/usr/bin/env bash
set -euo pipefail

tests_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
log_dir="${VLE_LOG_DIR:-/logs/verifier}"
py_bin="${VLE_PYTHON:-python3}"

mkdir -p "$log_dir"
rm -f "$log_dir/reward.txt" "$log_dir/report.json"
if ! "$py_bin" "$tests_dir/evaluate.py" \
    --gt "$tests_dir/gt.json" --pred "$workspace/answer.json" \
    --reward "$log_dir/reward.txt" --report "$log_dir/report.json" \
    > "$log_dir/judge.log" 2>&1; then
    cat "$log_dir/judge.log" >&2
    rm -f "$log_dir/reward.txt"
    exit 2
fi
test -s "$log_dir/reward.txt" && test -s "$log_dir/report.json" || exit 2
echo "reward: $(cat "$log_dir/reward.txt")"
