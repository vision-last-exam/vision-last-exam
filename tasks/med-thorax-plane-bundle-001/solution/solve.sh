#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PY_BIN="${VLE_PYTHON:-python3}"

export VLE_WORKSPACE_DIR="${VLE_WORKSPACE_DIR:-/workspace}"
export VLE_ANSWER_PATH="${VLE_ANSWER_PATH:-${VLE_WORKSPACE_DIR}/answer.json}"

"$PY_BIN" "$SCRIPT_DIR/solve.py"
