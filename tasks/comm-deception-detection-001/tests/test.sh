#!/usr/bin/env bash
set -euo pipefail

tests_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
log_dir="${VLE_LOG_DIR:-/logs/verifier}"
py_bin="${VLE_PYTHON:-python3}"

mkdir -p "$log_dir"
rm -f "$log_dir/reward.txt" "$log_dir/report.json"

# Invalid submissions score zero. Reserve exit 2 for verifier failures.
if ! "$py_bin" -I "$tests_dir/evaluate.py" \
    --gt "$tests_dir/gt.json" \
    --pred "$workspace/answer.json" \
    --reward "$log_dir/reward.txt" \
    --report "$log_dir/report.json" > "$log_dir/judge.log" 2>&1 \
    || [[ ! -s "$log_dir/reward.txt" || ! -s "$log_dir/report.json" ]]; then
    cat "$log_dir/judge.log" >&2
    rm -f "$log_dir/reward.txt" "$log_dir/report.json"
    exit 2
fi
echo "reward: $(cat "$log_dir/reward.txt")"
