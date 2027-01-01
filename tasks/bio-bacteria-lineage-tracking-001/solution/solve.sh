#!/usr/bin/env bash
# Oracle: writes the reference lineage answer derived from the dataset's expert
# per-frame instance segmentation masks. See authoring/PROVENANCE.md.
set -euo pipefail

workspace="${VLE_WORKSPACE_DIR:-/workspace}"
here="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"

mkdir -p "$workspace"
cp "$here/golden_answer.json" "$workspace/answer.json"
