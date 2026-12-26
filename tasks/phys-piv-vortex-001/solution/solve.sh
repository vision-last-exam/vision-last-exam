#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORKSPACE_DIR="${1:-/workspace}"

PYTHON_BIN="${PYTHON_BIN:-python3}"
"${PYTHON_BIN}" "${SCRIPT_DIR}/reference_solver.py" --workspace "${WORKSPACE_DIR}"
