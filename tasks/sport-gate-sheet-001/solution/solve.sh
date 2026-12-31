#!/usr/bin/env bash
set -euo pipefail
here="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
ws="${VLE_WORKSPACE_DIR:-/workspace}"
py="${VLE_PYTHON:-python3}"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=2
work="$(mktemp -d)"
trap 'rm -f -- "$work/map" && rmdir -- "$work"' EXIT
"$py" -I -B "$here/reconstruct.py" "$ws" "$work/map"
"$py" -I -B "$here/resolve.py" "$ws" "$work/map"
