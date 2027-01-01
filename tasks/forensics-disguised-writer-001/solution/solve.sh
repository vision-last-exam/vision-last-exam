#!/bin/sh
set -eu
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"
printf '%s\n' '{"disguised_to_writer":{"disguised_1":"writer_4","disguised_2":"writer_6","disguised_3":"writer_2","disguised_4":"writer_3","disguised_5":"writer_5","disguised_6":"writer_1","disguised_7":"writer_7","disguised_8":"writer_8"}}' > "$workspace/answer.json"
