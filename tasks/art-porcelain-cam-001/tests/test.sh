#!/bin/sh
set -eu
# evaluate.py writes reward.txt and report.json into the supplied log directory.
exec "${VLE_PYTHON:-python3}" "$(dirname "$0")/evaluate.py" "${VLE_WORKSPACE_DIR:-/workspace}" "${VLE_LOG_DIR:-/logs/verifier}"
