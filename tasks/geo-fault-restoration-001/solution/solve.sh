#!/bin/bash
set -eu
exec "${VLE_PYTHON:-python3}" "$(dirname "$0")/solve.py"
