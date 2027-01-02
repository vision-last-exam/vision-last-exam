#!/usr/bin/env bash
set -euo pipefail
export OPENBLAS_NUM_THREADS=1
exec "${VLE_PYTHON:-python3}" -B "$(dirname "$0")/readout.py" "${VLE_WORKSPACE_DIR:-/workspace}"
