#!/bin/sh
set -eu
here=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
log=${VLE_LOG_DIR:-/logs/verifier}
"${VLE_PYTHON:-python3}" -I "$here/evaluate.py"
test -s "$log/reward.txt" && test -s "$log/report.json"
