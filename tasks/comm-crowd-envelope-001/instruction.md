- `/workspace/ripple.mkv` — one silent, lossless grayscale video (192×96, 24 fps, 384 frames = 16.0 s). There is no audio, no face or person imagery, and no axes, text, ticks, labels, or container metadata. Frame `f` (`f = 0..383`) is generated pixel-by-pixel on an `x = 0..191` (left-to-right), `y = 0..95` (top-to-bottom) grid as
  `pixel = clip(round(60 + 100 * a_f + 50 * cos(2*pi*(x/16 + y/24 - f/12))), 0, 255)`,
  where `a_f` is the scalar low-frequency crowd energy envelope at frame `f`. The sinusoidal ripple has zero spatial mean over every frame, so the frame's mean pixel intensity equals `60 + 100 * a_f` up to 8-bit rounding.
- `/workspace/speakers.json` — the 8 speaker channels `S1`..`S8` and their calibrated positive channel gains (`gain`).
- `/workspace/candidates.json` — the closed list of 12 candidate utterances `U01`..`U12`, each with its official transcript text, its duration in whole time slices (`duration_slices`, in `{3, 4, 5, 6}`), and `slice_energy`: the normalized low-frequency (0–8 Hz) energy envelope mean for each of its slices. Values lie in `[0.08, 0.72]`.

The video is a time-multiplexed sparse crowd recording:

- The 16.0 s timeline is divided into `32` consecutive time slices of `0.5 s` (`12` frames) each. In every slice **exactly one** speaker is active, so each column of the active matrix has exactly one `1`.
- Each speaker is assigned **one** of the 12 candidate utterances, with all 8 speakers assigned **different** candidates (4 of the 12 candidates are unused decoys).
- When speaker `S` is active, it advances to the next slice of its assigned utterance: if `S` is assigned a candidate with `k = duration_slices`, then `S` is active in exactly `k` of the 32 slices, and at its `j`-th active slice (chronological, `j = 0..k-1`) its unscaled envelope is the candidate's `slice_energy[j]`. When `S` is not active, its utterance does not advance.
- The envelope in an active slice is scaled by that speaker's gain. For slice `t` (`0..31`), let `y_t` be the mean of the 12 recovered frame envelopes `a_f` over frames `12t..12t+11`. Then, for the unique speaker `S` active in slice `t` and its assigned candidate at local slice `j`:
  `y_t = gain(S) * slice_energy[j]`.
  The within-slice 12-frame contour varies with the source recording's low-frequency envelope, but its slice mean obeys this exact relation up to 8-bit frame rounding (less than `0.001`; treat products within `0.001` as equal when solving).

Recover the complete ordered active matrix and the speaker-to-utterance assignment.

Scoring rules:
- The answer is strictly binary: `reward = 1` if and only if **all 256** entries of `active_matrix` (`8` speakers × `32` slices) and **all 8** entries of `utterance_assignment` exactly match the reference; any single mismatch gives `reward = 0`.
- `active_matrix` must have exactly the keys `S1`..`S8`; each value must be a JSON array of exactly `32` integers, each `0` or `1` (not booleans, floats, strings, `null`, `NaN`, or `Infinity`).
- `utterance_assignment` must have exactly the keys `S1`..`S8`; each value must be one of the strings `U01`..`U12`, and the 8 assigned utterance IDs must be distinct.
- No extra or missing top-level, speaker-level, or utterance-level keys are allowed. Duplicate JSON keys and whitespace-colliding keys are rejected.

Write your prediction to `/workspace/answer.json` using this exact structure (the arrays and assignments below are illustrative placeholders, not the reference answer):

```json
{
  "active_matrix": {
    "S1": [1, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0],
    "S2": [0, 1, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0],
    "S3": [0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0],
    "S4": [0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0],
    "S5": [0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0],
    "S6": [0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0],
    "S7": [0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 1, 0],
    "S8": [0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 1]
  },
  "utterance_assignment": {
    "S1": "U01",
    "S2": "U02",
    "S3": "U03",
    "S4": "U04",
    "S5": "U05",
    "S6": "U06",
    "S7": "U07",
    "S8": "U08"
  }
}
```
