#!/bin/sh
set -eu
HERE="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
WORKSPACE="${VLE_WORKSPACE_DIR:-/workspace}"
LOG="${VLE_LOG_DIR:-/logs/verifier}"
PRED="${VLE_PRED_FILE:-$WORKSPACE/answer.json}"
mkdir -p "$LOG"
python3 "$HERE/evaluate.py" "$HERE/gt.json" "$PRED" "$LOG/reward.txt" "$LOG/report.json"
