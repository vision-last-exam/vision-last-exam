#!/usr/bin/env bash
# Exit 2 only on verifier failure.
set -uo pipefail

here="$(cd -- "$(dirname -- "$0")" && pwd)"
answer="${VLE_WORKSPACE_DIR:-/workspace}/answer.json"
logs="${VLE_LOG_DIR:-/logs/verifier}"

mkdir -p "$logs" || exit 2
rm -f "$logs/reward.txt" "$logs/report.json" || exit 2

if "${VLE_PYTHON:-python3}" "$here/evaluate.py" "$here/gt.json" "$answer" "$logs" 2>&1 | tee "$logs/verifier.log" && [ -s "$logs/reward.txt" ]; then
  exit 0
fi
echo "the verifier could not judge the submission" | tee -a "$logs/verifier.log"
exit 2
