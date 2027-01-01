#!/usr/bin/env bash
# Writes 0 or 1 to /logs/verifier/reward.txt. Exit code 2 only if the verifier itself cannot run.
set -uo pipefail

here="$(cd -- "$(dirname -- "$0")" && pwd)"
answer="${VLE_WORKSPACE_DIR:-/workspace}/answer.json"
logs="${VLE_LOG_DIR:-/logs/verifier}"

mkdir -p "$logs" || exit 2
rm -f "$logs/reward.txt" "$logs/report.json" || exit 2

if "${VLE_PYTHON:-python3}" "$here/evaluate.py" "$here/gt.json" "$answer" "$logs" 2>&1 | tee "$logs/verifier.log" && [ -s "$logs/reward.txt" ]; then
  exit 0
fi
rm -f "$logs/reward.txt"
echo "the verifier could not judge the submission" | tee -a "$logs/verifier.log"
exit 2
