#!/bin/bash
set -eu
exec "${VLE_PYTHON:-python3}" -B "$(dirname "$0")/invert.py" "${VLE_WORKSPACE_DIR:-/workspace}"
