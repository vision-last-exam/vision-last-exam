#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VLE_WORKSPACE_DIR="${VLE_WORKSPACE_DIR:-/workspace}"
VLE_LOG_DIR="${VLE_LOG_DIR:-/logs/verifier}"
VLE_PYTHON="${VLE_PYTHON:-python3}"
VLE_PRED_FILE="${VLE_PRED_FILE:-${VLE_WORKSPACE_DIR}/answer.json}"
REWARD_PATH="${REWARD_PATH:-${VLE_LOG_DIR}/reward.txt}"
REPORT_PATH="${REPORT_PATH:-${VLE_LOG_DIR}/report.json}"

mkdir -p "$(dirname "${REWARD_PATH}")" "$(dirname "${REPORT_PATH}")"

set +e
"${VLE_PYTHON}" "${SCRIPT_DIR}/evaluate.py" \
  --gt "${SCRIPT_DIR}/gt.json" \
  --pred "${VLE_PRED_FILE}" \
  --reward "${REWARD_PATH}" \
  --report "${REPORT_PATH}"
RC=$?
set -e

if [[ "${RC}" -ne 0 ]]; then
  exit 2
fi
exit 0
