#!/bin/sh
set -eu
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
here=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
exec "${VLE_PYTHON:-python3}" -I "$here/recover.py"
