#!/usr/bin/env bash
set -euo pipefail

# Replay the contributor's reference for verifier testing. This does not date the image.
workdir="${VLE_WORKSPACE_DIR:-/workspace}"
printf '%s\n' '{"years":8}' > "$workdir/answer.json"
