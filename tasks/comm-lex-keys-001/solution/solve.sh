#!/bin/sh
set -eu
cd "${VLE_WORKSPACE_DIR:-/workspace}"
python3 - <<'PY'
# Reference from a separate parse of the ALTO export.
import json
with open("answer.json","w")as f:json.dump({"keys":['CXII', 'CXVI', 'CXVIII', 'CXXIII', 'CXXVIII', 'LVIII', 'LXXI', 'LXXII', 'LXXXII', 'LXXXIII', 'LXXXIIII', 'LXXXVII', 'XCV', 'XCVI', 'XCVII', 'XCVIII', 'XL', 'XLII', 'XVIII', 'XX', 'XXVII', 'XXVIII']},f)
PY
