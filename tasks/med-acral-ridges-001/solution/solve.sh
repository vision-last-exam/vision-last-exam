#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"
cp "$here/reference.json" "$workspace/answer.json"
