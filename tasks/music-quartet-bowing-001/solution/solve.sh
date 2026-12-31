#!/usr/bin/env bash
set -euo pipefail

WORKSPACE_DIR="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$WORKSPACE_DIR"

cat <<'JSON_EOF' > "$WORKSPACE_DIR/answer.json"
{
  "matches": {
    "video_01.mp4": "audio_G.wav",
    "video_02.mp4": "audio_V.wav",
    "video_03.mp4": "audio_P.wav",
    "video_04.mp4": "audio_N.wav",
    "video_05.mp4": "audio_H.wav",
    "video_06.mp4": "audio_Q.wav",
    "video_07.mp4": "audio_C.wav",
    "video_08.mp4": "audio_U.wav"
  }
}
JSON_EOF
