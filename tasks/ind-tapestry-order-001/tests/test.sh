#!/bin/sh
set -eu
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
"${VLE_PYTHON:-python3}" -I -B "$here/evaluate.py"
logs=${VLE_LOG_DIR:-/logs/verifier}
test -s "$logs/reward.txt"
test -s "$logs/report.json"
