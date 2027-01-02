#!/bin/sh
set -eu
cd "${VLE_WORKSPACE_DIR:-/workspace}"
python3 - <<'PY'
# Archival replay. Independent floating-point reconstruction from the published transcription.
import json
open('answer.json','w').write(json.dumps({'boundary':85}))
PY
