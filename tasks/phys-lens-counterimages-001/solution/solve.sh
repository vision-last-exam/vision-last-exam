#!/usr/bin/env bash
set -eu
"${VLE_PYTHON:-python3}" "$(dirname "$0")/invert.py"
