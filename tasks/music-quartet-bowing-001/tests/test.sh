#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PYTHON_BIN="${VLE_PYTHON:-python3}"
export VLE_WORKSPACE_DIR="${VLE_WORKSPACE_DIR:-/workspace}"
export VLE_LOG_DIR="${VLE_LOG_DIR:-/logs/verifier}"
export PYTHONDONTWRITEBYTECODE=1

mkdir -p "$VLE_LOG_DIR"
"$PYTHON_BIN" "$SCRIPT_DIR/evaluate.py"
test -f "$VLE_LOG_DIR/reward.txt" && test -f "$VLE_LOG_DIR/report.json"
