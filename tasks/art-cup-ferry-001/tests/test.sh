#!/bin/sh
set -eu
# evaluate.py writes reward.txt and report.json under VLE_LOG_DIR.
exec "${VLE_PYTHON:-python3}" "$(dirname "$0")/evaluate.py"
