#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORKSPACE_DIR="${VLE_WORKSPACE_DIR:-/workspace}"
PYTHON_BIN="${VLE_PYTHON:-python3}"

mkdir -p "$WORKSPACE_DIR"

OMP_NUM_THREADS=1 "$PYTHON_BIN" "$SCRIPT_DIR/solve.py" \
  --workspace "$WORKSPACE_DIR" \
  --output "$WORKSPACE_DIR/answer.json"
