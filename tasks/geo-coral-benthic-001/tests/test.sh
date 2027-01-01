#!/usr/bin/env bash
set -euo pipefail

WORKSPACE_DIR="${VLE_WORKSPACE_DIR:-/workspace}"
LOG_DIR="${VLE_LOG_DIR:-/logs/verifier}"
PYTHON_BIN="${VLE_PYTHON:-python3}"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

mkdir -p "${LOG_DIR}"
"$PYTHON_BIN" "${SCRIPT_DIR}/evaluate.py" \
  --workspace "${WORKSPACE_DIR}" \
  --gt "${SCRIPT_DIR}/ground_truth.json" \
  --log-dir "${LOG_DIR}"

test -f "${LOG_DIR}/reward.txt"
test -f "${LOG_DIR}/report.json"
