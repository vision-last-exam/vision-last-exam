#!/usr/bin/env bash
set -u

HERE="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
WORKSPACE_DIR="${VLE_WORKSPACE_DIR:-/workspace}"
LOG_DIR="${VLE_LOG_DIR:-/logs/verifier}"
PYTHON_BIN="${VLE_PYTHON:-python3}"

mkdir -p "${LOG_DIR}"
"${PYTHON_BIN}" -I "${HERE}/evaluate.py" \
    --answer "${WORKSPACE_DIR}/answer.json" \
    --gt "${HERE}/gt.json" \
    --reward "${LOG_DIR}/reward.txt" \
    --report "${LOG_DIR}/report.json" || true

if [ ! -f "${LOG_DIR}/reward.txt" ]; then
    echo "0" > "${LOG_DIR}/reward.txt"
fi
if [ ! -f "${LOG_DIR}/report.json" ]; then
    echo '{"reward": 0, "error": "Evaluator did not write report.json"}' > "${LOG_DIR}/report.json"
fi
exit 0
