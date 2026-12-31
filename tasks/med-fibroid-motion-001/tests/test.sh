#!/usr/bin/env bash
set -euo pipefail
WORKSPACE_DIR="${VLE_WORKSPACE_DIR:-/workspace}"
LOG_DIR="${VLE_LOG_DIR:-/logs/verifier}"
TESTS_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PY="${VLE_PYTHON:-python3}"
mkdir -p "${LOG_DIR}"
"${PY}" "${TESTS_DIR}/evaluate.py" \
  --gt "${TESTS_DIR}/gt.json" \
  --pred "${WORKSPACE_DIR}/answer.json" \
  --reward "${LOG_DIR}/reward.txt" \
  --report "${LOG_DIR}/report.json"
