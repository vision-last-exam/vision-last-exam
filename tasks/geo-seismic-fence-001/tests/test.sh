#!/usr/bin/env bash
set -uo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORKSPACE_DIR="${VLE_WORKSPACE_DIR:-/workspace}"
LOG_DIR="${VLE_LOG_DIR:-/logs/verifier}"
PYTHON_BIN="${VLE_PYTHON:-python3}"

mkdir -p "$LOG_DIR"

"$PYTHON_BIN" "$SCRIPT_DIR/evaluate.py" \
  --answer "$WORKSPACE_DIR/answer.json" \
  --gt "$SCRIPT_DIR/gt.json" \
  --reward "$LOG_DIR/reward.txt" \
  --report "$LOG_DIR/report.json"

RC=$?
if [ "$RC" -ne 0 ] || [ ! -f "$LOG_DIR/reward.txt" ] || [ ! -f "$LOG_DIR/report.json" ]; then
  printf '0\n' > "$LOG_DIR/reward.txt"
  printf '{"reward": 0, "valid_submission": false, "error": "verifier_runner_failure"}\n' > "$LOG_DIR/report.json"
fi
exit 0
