#!/usr/bin/env bash
set -uo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export VLE_WORKSPACE_DIR="${VLE_WORKSPACE_DIR:-/workspace}"
export VLE_LOG_DIR="${VLE_LOG_DIR:-/logs/verifier}"
mkdir -p "$VLE_LOG_DIR"

PYTHON_BIN="python3"
if ! "$PYTHON_BIN" -c "import sys" >/dev/null 2>&1; then
  PYTHON_BIN="python"
fi

if ! "$PYTHON_BIN" "$SCRIPT_DIR/evaluate.py"; then
  printf '0\n' > "$VLE_LOG_DIR/reward.txt"
  printf '{"reward": 0, "error": "verifier invocation failed"}\n' > "$VLE_LOG_DIR/report.json"
fi
exit 0
