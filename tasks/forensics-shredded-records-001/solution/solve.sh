#!/usr/bin/env bash
set -euo pipefail
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"
cat > "$workspace/answer.json" <<'JSON'
{
  "collaborators": ["Duck", "Bob C", "George", "DAVE", "PK"],
  "note": {"salutation": "Comrade", "year": "1937", "surname": "Litvak"},
  "fragments": ["GNED\"B", "YPROH", "IAS\"SI"]
}
JSON
