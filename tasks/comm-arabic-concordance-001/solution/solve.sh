#!/bin/bash
set -eu
# Reference transcription. The reasoning and construction are documented separately.
cat > /workspace/answer.json <<'END_JSON'
[[[18, 27], [3]], [[1, 25], [8]], [[16], [16]], [[35], [1]], [[31], [2, 6]], [[30], [2]], [[10, 26], [6, 8]], [[19], [22]], [[27], [3]], [[24], [8]], [[35], [4]], [[6, 21], [1]], [[12, 23], [1]], [[28], [4]]]
END_JSON
