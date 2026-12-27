#!/usr/bin/env bash
set -euo pipefail
WORKSPACE_DIR="${VLE_WORKSPACE_DIR:-/workspace}"
LOG_DIR="${VLE_LOG_DIR:-/logs/verifier}"
PYTHON_BIN="${VLE_PYTHON:-python3}"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
mkdir -p "$LOG_DIR"
VLE_WORKSPACE_DIR="$WORKSPACE_DIR" VLE_LOG_DIR="$LOG_DIR" "$PYTHON_BIN" "$SCRIPT_DIR/evaluate.py" \
  --pred "$WORKSPACE_DIR/answer.json" \
  --gt "$SCRIPT_DIR/gt.json" \
  --reward "$LOG_DIR/reward.txt" \
  --report "$LOG_DIR/report.json"
