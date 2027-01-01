#!/usr/bin/env bash
set -euo pipefail

workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"

cat <<'EOF' > "$workspace/answer.json"
{
  "mapping": {
    "video_01": "audio_05",
    "video_02": "audio_06",
    "video_03": "audio_07",
    "video_04": "audio_01",
    "video_05": "audio_04",
    "video_06": "audio_08",
    "video_07": "audio_02",
    "video_08": "audio_03"
  }
}
EOF
