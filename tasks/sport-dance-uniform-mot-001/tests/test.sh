#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LOG_DIR="${VLE_LOG_DIR:-/logs/verifier}"
WS_DIR="${VLE_WORKSPACE_DIR:-/workspace}"
export VLE_LOG_DIR="$LOG_DIR"
export VLE_PRED_PATH="${VLE_PRED_PATH:-$WS_DIR/answer.json}"

mkdir -p "$LOG_DIR"
python3 "$SCRIPT_DIR/evaluate.py"
test -f "$LOG_DIR/reward.txt"
test -f "$LOG_DIR/report.json"
