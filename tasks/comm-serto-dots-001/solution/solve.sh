#!/bin/sh
set -eu
cd "${VLE_WORKSPACE_DIR:-/workspace}"
python3 - <<'PY'
# Diplomatic reference replay. The extraction is in authoring/build.py.
from pathlib import Path
Path('answer.json').write_text('{"pointing": "USDSSDSSDSSDDUUUDUUDDDSUDDDDUUUSDSDDUSSSDSDDDDUUDD"}\n')
PY
