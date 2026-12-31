## Task

Using the per-key acoustic signatures calibrated from Segment 1 together with inter-keystroke timing and macro wrist-shift cues, recover all **15 target words** typed in Segment 2 in exact order.

## Inputs

You are given an overhead desk recording (`/workspace/input.mp4`) of a typist typing continuously on a mechanical keyboard (QWERTY layout, zero typos, space-separated lowercase English words, no punctuation). The monitor, keyboard, and fingers are completely occluded; only the bottom desk edge (lower wrists/palms) and the synchronized 48 kHz mechanical keystroke audio are available.

The video contains two segments separated by title slates:
1. **Segment 1 — Acoustic Calibration** (`t ≈ 1.50 s` to `7.07 s`): The typist types the following **known 14-word calibration sequence** on the exact same keyboard and microphone:
   > `these should open still leave against must also use life large day since say`
2. **Segment 2 — Blind Target Sequence** (`t ≈ 8.57 s` to `14.14 s`): Without changing keyboard, microphone, or hand posture, the typist immediately types **15 unknown lowercase English words** (space-separated, zero typos, standard common English words, randomly sampled without sentence grammar).

## Requirements

Keep the words in their original order.

## Output Format

Write your final answer to `/workspace/answer.json` using the exact JSON schema below:

```json
{
  "words": [
    "word1",
    "word2",
    "...",
    "word15"
  ]
}
```

## Scoring

- The evaluator normalizes each predicted word to lowercase ASCII letters and compares position-by-position against the 15 ground-truth words.
- **Pass rule**: Recover all **15 of 15 words** (`100%` exact word match at their correct positions) for `reward = 1.0`; otherwise `0.0`.
