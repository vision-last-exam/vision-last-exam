#!/usr/bin/env bash
set -euo pipefail

"${VLE_PYTHON:-python3}" "$(dirname "$0")/evaluate.py"
logdir="${VLE_LOG_DIR:-/logs/verifier}"
test -s "$logdir/reward.txt"
test -s "$logdir/report.json"
