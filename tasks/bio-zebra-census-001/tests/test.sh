#!/usr/bin/env bash
set -eu
# evaluate.py writes reward.txt and report.json
"${VLE_PYTHON:-python3}" "$(dirname "$0")/evaluate.py"
