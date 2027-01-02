#!/usr/bin/env bash
set -u

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORKSPACE_DIR="${VLE_WORKSPACE_DIR:-/workspace}"
LOG_DIR="${VLE_LOG_DIR:-/logs/verifier}"
PY_BIN="${VLE_PYTHON:-python3}"

mkdir -p "$LOG_DIR"

"$PY_BIN" -I "$SCRIPT_DIR/evaluate.py" \
  --answer "$WORKSPACE_DIR/answer.json" \
  --gt "$SCRIPT_DIR/gt.json" \
  --reward-out "$LOG_DIR/reward.txt" \
  --report-out "$LOG_DIR/report.json"
rc=$?

if [ $rc -ne 0 ] || [ ! -f "$LOG_DIR/reward.txt" ]; then
  printf "0\n" > "$LOG_DIR/reward.txt"
fi

exit 0
