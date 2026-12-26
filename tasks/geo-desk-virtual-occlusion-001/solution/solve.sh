#!/bin/sh
set -eu
HERE="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
WORKSPACE="${VLE_WORKSPACE_DIR:-/workspace}"
cp "$HERE/reference.json" "$WORKSPACE/answer.json"
