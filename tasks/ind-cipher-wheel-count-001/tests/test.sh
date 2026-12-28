#!/usr/bin/env bash
# Harbor verifier entry for ind-cipher-wheel-count-001.
# Writes scalar reward in [0, 1] to /logs/verifier/reward.txt and diagnostics to /logs/verifier/report.json.
#   exit 0 = judged (reward written); exit 2 = verifier runtime error.
set -uo pipefail

tests_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
log_dir="${VLE_LOG_DIR:-/logs/verifier}"
py_bin="${VLE_PYTHON:-python3}"

mkdir -p "$log_dir"
rm -f "$log_dir/reward.txt" "$log_dir/report.json"

if ! command -v "$py_bin" >/dev/null 2>&1; then
  echo "verifier error: python3 is not installed" | tee "$log_dir/judge.log"
  exit 2
fi

"$py_bin" "$tests_dir/evaluate.py" \
  --gt "$tests_dir/gt.json" \
  --pred "$workspace/answer.json" \
  --reward "$log_dir/reward.txt" \
  --report "$log_dir/report.json" > "$log_dir/judge.log" 2>&1
code=$?
cat "$log_dir/judge.log"

if [ "$code" -ne 0 ] || [ ! -s "$log_dir/reward.txt" ]; then
  rm -f "$log_dir/reward.txt"
  echo "verifier error: evaluate.py exited with code $code" | tee -a "$log_dir/judge.log"
  exit 2
fi

reward="$(tr -d '[:space:]' < "$log_dir/reward.txt")"
if [ "$reward" != "0" ] && [ "$reward" != "1" ]; then
  rm -f "$log_dir/reward.txt"
  echo "verifier error: reward must be 0 or 1, got '$reward'" | tee -a "$log_dir/judge.log"
  exit 2
fi

echo "reward: $reward"
exit 0