# Polyphonic String-Quintet Sheet-Music to Live Performance Alignment

## Workspace

In `/workspace/`, you are given materials from a single live five-instrument string quintet recording (two violins, two violas, and cello performing the same work throughout, without printed measure numbers):

- `scores/`: **30 shuffled five-stave sheet-music system images** (`scores/score_01.png` through `scores/score_30.png`), each depicting one consecutive system of the quintet score (from top to bottom: Violin I in treble clef, Violin II in treble clef, Viola I in alto clef, Viola II in alto clef, and Cello in bass clef).
- `clips/`: **30 shuffled audio-visual performance clips** (`clips/clip_01.mp4` through `clips/clip_30.mp4`, `640x360`, `29.97 fps`, `48 kHz` audio), each capturing the same five musicians performing one of the 30 score systems.

Each score system in `scores/` corresponds to **exactly one** performance clip in `clips/` (an exact 1-to-1 bijection).

## Task

Determine the exact 1-to-1 correspondence between every sheet-music system (`score_01` through `score_30`) and the live audio-visual performance clip (`clip_01` through `clip_30`) in which those exact measures are played.

## Output Format

Write your final answer to `/workspace/answer.json` as strict UTF-8 JSON containing **only** the top-level key `"matches"`, mapping each score ID (`"score_01"` through `"score_30"`) to its unique matching clip ID (`"clip_01"` through `"clip_30"`). Every clip ID must appear **exactly once** (valid bijection). Reject duplicate or whitespace-colliding keys, `NaN`, and `Infinity`.

Illustrative schema example (placeholder values only):

```json
{
  "matches": {
    "score_01": "clip_17",
    "score_02": "clip_04"
  }
}
```

## Scoring

- Binary reward (`1` or `0`).
- Exact match is required on **all 30** score-to-clip pairs (`30/30`, `100%` accuracy) with a valid 1-to-1 bijection. Any swapped or misassigned pair, missing/extra key, duplicate clip assignment, or invalid JSON yields reward `0`.
