#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LOG_DIR="${VLE_LOG_DIR:-/logs/verifier}"
PY_BIN="${VLE_PYTHON:-python3}"

mkdir -p "$LOG_DIR"
export VLE_WORKSPACE_DIR="${VLE_WORKSPACE_DIR:-/workspace}"
export VLE_LOG_DIR="$LOG_DIR"

if ! "$PY_BIN" "$SCRIPT_DIR/evaluate.py"; then
  printf '0\n' > "$LOG_DIR/reward.txt"
  printf '{"reward": 0, "error": "evaluate_failed"}\n' > "$LOG_DIR/report.json"
fi
