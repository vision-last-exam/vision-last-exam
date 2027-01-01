#!/bin/sh
set -eu
exec "${VLE_PYTHON:-python3}" "$(dirname "$0")/invert.py" "${VLE_WORKSPACE_DIR:-/workspace}"
