#!/bin/sh
set -eu
exec "${VLE_PYTHON:-python3}" -B "$(dirname "$0")/restore.py"
