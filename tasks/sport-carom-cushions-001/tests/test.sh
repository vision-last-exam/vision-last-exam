#!/usr/bin/env bash
set -euo pipefail

TASK_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
WORKSPACE_DIR="${VLE_WORKSPACE_DIR:-/workspace}"
LOG_DIR="${VLE_LOG_DIR:-/logs/verifier}"
PYTHON_BIN="${VLE_PYTHON:-python3}"

mkdir -p "$LOG_DIR"
"$PYTHON_BIN" "$TASK_DIR/tests/evaluate.py" \
  --gt "$TASK_DIR/tests/gt.json" \
  --pred "$WORKSPACE_DIR/answer.json" \
  --reward "$LOG_DIR/reward.txt" \
  --report "$LOG_DIR/report.json"
