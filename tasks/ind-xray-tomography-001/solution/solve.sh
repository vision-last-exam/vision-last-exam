#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PYTHON_BIN="${VLE_PYTHON:-python3}"
WORKSPACE_DIR="${VLE_WORKSPACE_DIR:-/workspace}"

exec "${PYTHON_BIN}" "${SCRIPT_DIR}/reference_solver.py" --workspace "${WORKSPACE_DIR}"
