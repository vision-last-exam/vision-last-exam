#!/bin/sh
set -eu
WORK=${VLE_WORKSPACE_DIR:-/workspace}
LOG=${VLE_LOG_DIR:-/logs/verifier}
PRED=${VLE_PRED_FILE:-$WORK/answer.json}
ASSETS=${VLE_ASSETS_DIR:-$WORK/assets}
mkdir -p "$LOG"
python3 "$(dirname "$0")/evaluate.py" "$PRED" "$(dirname "$0")/gt.json" "$ASSETS" "$LOG"
# Evaluator writes the required binary reward and structured report.
test -f "$LOG/reward.txt"
test -f "$LOG/report.json"
