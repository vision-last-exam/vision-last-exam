#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ANSWER_PATH="${ANSWER_PATH:-/workspace/answer.json}"
GT_PATH="${GT_PATH:-${SCRIPT_DIR}/gt.json}"
VERIFIER_LOG_DIR="${VERIFIER_LOG_DIR:-/logs/verifier}"
REWARD_PATH="${REWARD_PATH:-${VERIFIER_LOG_DIR}/reward.txt}"
REPORT_PATH="${REPORT_PATH:-${VERIFIER_LOG_DIR}/report.json}"
PY_BIN="${VLE_PYTHON:-python3}"

mkdir -p "$(dirname "${REWARD_PATH}")" "$(dirname "${REPORT_PATH}")"

"${PY_BIN}" "${SCRIPT_DIR}/evaluate.py" \
  --answer "${ANSWER_PATH}" \
  --gt "${GT_PATH}" \
  --reward "${REWARD_PATH}" \
  --report "${REPORT_PATH}"
