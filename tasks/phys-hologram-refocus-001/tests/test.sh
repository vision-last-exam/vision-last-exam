#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VLE_WORKSPACE_DIR="${VLE_WORKSPACE_DIR:-/workspace}"
VLE_LOG_DIR="${VLE_LOG_DIR:-/logs/verifier}"
VLE_PYTHON="${VLE_PYTHON:-python3}"
VLE_PRED_FILE="${VLE_PRED_FILE:-${VLE_WORKSPACE_DIR}/answer.json}"

mkdir -p "${VLE_LOG_DIR}"

set +e
"${VLE_PYTHON}" "${SCRIPT_DIR}/evaluate.py" \
  --gt "${SCRIPT_DIR}/gt.json" \
  --pred "${VLE_PRED_FILE}" \
  --reward "${VLE_LOG_DIR}/reward.txt" \
  --report "${VLE_LOG_DIR}/report.json"
RC=$?
set -e

if [[ "${RC}" -ne 0 ]]; then
  exit 2
fi
exit 0
