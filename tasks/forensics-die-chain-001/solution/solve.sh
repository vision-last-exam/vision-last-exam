#!/bin/bash
set -euo pipefail
exec "${VLE_PYTHON:-python3}" "$(dirname "$0")/solve.py"
