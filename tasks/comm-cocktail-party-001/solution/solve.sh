#!/usr/bin/env bash
set -euo pipefail
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"
# Reference answers from the source alignments. See authoring/recovery for model inference.
cat > "$workspace/answer.json" <<'JSON'
{
  "clip01": {
    "TL": "set white by o nine soon",
    "TR": "bin blue in r six please",
    "BL": "place white by y zero again",
    "BR": "set green with j one now"
  },
  "clip02": {
    "TL": "set blue with u two soon",
    "TR": "lay blue by y one soon",
    "BL": "set green in i five again",
    "BR": "place green with y seven now"
  },
  "clip03": {
    "TL": "bin red in z five soon",
    "TR": "bin green at h two again",
    "BL": "place green by q seven now",
    "BR": "place white by q four now"
  },
  "clip04": {
    "TL": "set green with x one soon",
    "TR": "lay blue at q six please",
    "BL": "place red by x two soon",
    "BR": "lay green in z zero soon"
  },
  "clip05": {
    "TL": "lay blue at q two now",
    "TR": "place green by r zero again",
    "BL": "bin red in z six now",
    "BR": "lay green in z one now"
  },
  "clip06": {
    "TL": "set green with x four please",
    "TR": "set blue by u zero soon",
    "BL": "set green with j four please",
    "BR": "lay blue by y one please"
  },
  "clip07": {
    "TL": "set green at i five please",
    "TR": "place green in k one again",
    "BL": "set green in o four now",
    "BR": "set green by j two again"
  },
  "clip08": {
    "TL": "bin blue by m zero again",
    "TR": "set white in h six now",
    "BL": "lay blue by y one now",
    "BR": "lay green by f nine again"
  },
  "clip09": {
    "TL": "bin green by u two now",
    "TR": "bin white with u zero please",
    "BL": "lay white at r six again",
    "BR": "place green with k nine now"
  },
  "clip10": {
    "TL": "set green in i two now",
    "TR": "lay blue with k six soon",
    "BL": "place red by j four please",
    "BR": "place red by x one now"
  }
}
JSON
