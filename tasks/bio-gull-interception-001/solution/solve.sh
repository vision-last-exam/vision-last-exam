#!/usr/bin/env bash
set -eu
cat > "${VLE_WORKSPACE_DIR:-/workspace}/answer.json" <<EOF
{"count":3,"outcomes":["exit","held","dropped","exit","held","exit","held"],"contacts":[null,[112,557,320],[163,206,493],null,[318,153,238],null,[469,576,94]]}
EOF
