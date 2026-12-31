#!/usr/bin/env bash
set -eu
mkdir -p "${VLE_WORKSPACE_DIR:-/workspace}"
printf '%s\n' '{"side":["E","C","D","F","A","B"]}' > "${VLE_WORKSPACE_DIR:-/workspace}/answer.json"
