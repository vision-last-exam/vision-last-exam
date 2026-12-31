#!/bin/sh
set -eu
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
exec "${VLE_PYTHON:-python3}" -I -B "$here/weave.py"
