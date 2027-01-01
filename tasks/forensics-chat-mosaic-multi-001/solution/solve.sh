#!/usr/bin/env bash
set -euo pipefail
mkdir -p "${VLE_WORKSPACE_DIR:-/workspace}"

cat <<'EOF' > "${VLE_WORKSPACE_DIR:-/workspace}/answer.json"
{
  "answers": {
    "chat_01": "七点半在东门集合",
    "chat_02": "大门密码是八三九二",
    "chat_03": "Roll back to v2.4.1",
    "chat_04": "Terminal 2 Gate B14",
    "chat_05": "訂位代號是六四五八",
    "chat_06": "週四下午三點評審"
  }
}
EOF
