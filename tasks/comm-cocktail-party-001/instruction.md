# Four voices, ten mixtures

The ten videos in `/workspace/` are named `clip01.mp4` through `clip10.mp4`. Each lasts three seconds. Four people give separate English instructions at overlapping times. A single mono track mixes their voices. The four panels show synchronized mouth movements. Each speaker stays in one panel for the whole clip. Panel positions can change between clips.

Recover the instruction spoken in each panel of each clip. Keep the spoken word order. Each instruction has six words. Write the fourth word as a single English letter and spell the fifth word, a digit, out in English. No timestamps or speaker names are required.

Write one UTF-8 JSON object to `/workspace/answer.json`, at most 16,384 bytes without a byte order mark. Use exactly the ten keys `clip01`, `clip02`, `clip03`, `clip04`, `clip05`, `clip06`, `clip07`, `clip08`, `clip09`, `clip10`. Each value must be an object with exactly four string entries, in the following format from the viewer's perspective.

```json
{
  "TL": "<top-left transcript>",
  "TR": "<top-right transcript>",
  "BL": "<bottom-left transcript>",
  "BR": "<bottom-right transcript>"
}
```

Keys are case-sensitive and may appear in any order. Each required key must occur exactly once in its object. For transcript values, the grader replaces Unicode punctuation (category P) with spaces, splits on whitespace, and ignores case. Each result must have exactly six words consisting only of English letters A–Z or a–z. The four normalized instructions within a clip must be distinct.

The score is 1 only if all 40 instructions match their clip and panel exactly after normalization. Any word error, swapped assignment, missing or extra entry, duplicate key, wrong value type or invalid submission scores 0. There is no partial credit.
