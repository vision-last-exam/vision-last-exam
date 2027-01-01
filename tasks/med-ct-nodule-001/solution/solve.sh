#!/bin/bash
set -eu
"${VLE_PYTHON:-python3}" -B "$(dirname "$0")/solve.py"
