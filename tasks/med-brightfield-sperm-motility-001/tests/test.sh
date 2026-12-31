#!/usr/bin/env bash
# Harbor verifier entry for vle/med-brightfield-sperm-motility-001.
# Writes scalar reward in {0, 1} to /logs/verifier/reward.txt and diagnostics to /logs/verifier/report.json.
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
  echo "verifier error: evaluate.py exited with code $code"
  exit 2
fi

echo "reward: $(cat "$log_dir/reward.txt")"
exit 0
