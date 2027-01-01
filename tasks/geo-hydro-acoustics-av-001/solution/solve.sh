#!/usr/bin/env bash
set -euo pipefail
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"
cat <<'EOF' > "$workspace/answer.json"
{
  "mapping": {
    "video_01.mp4": "audio_02.wav",
    "video_02.mp4": "audio_03.wav",
    "video_03.mp4": "audio_08.wav",
    "video_04.mp4": "audio_06.wav",
    "video_05.mp4": "audio_01.wav",
    "video_06.mp4": "audio_04.wav",
    "video_07.mp4": "audio_05.wav",
    "video_08.mp4": "audio_07.wav"
  }
}
EOF
