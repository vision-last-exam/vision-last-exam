You are given **5 silent real-camera laboratory videos** (`/workspace/clips/clip_01.mp4` through `/workspace/clips/clip_05.mp4`, each `384×600` at `25.0 fps`, `20.0 s` duration = `500` frames) capturing a 3-story bolted aluminum structural frame undergoing micro-amplitude (`< 0.02 px` RMS) hammer-excited free lateral vibration across three distinct structural lateral-stiffness configurations.

All audio has been removed and the clips are shuffled. In each trial, the frame was simultaneously instrumented with **200 Hz physical piezoelectric accelerometers** mounted along the in-plane horizontal swaying axis (image `x` direction, left–right across the vertical aluminum uprights).

### Task

1. Using sub-pixel motion / local spatial phase analysis on the vertical structural uprights, recover the **fundamental first-mode in-plane horizontal lateral bending natural frequency** $f_1$ (in **Hz**, lying in `[2.0, 6.0] Hz`) of the aluminum frame for each clip (`"clip_01"` .. `"clip_05"`). Specifically, ground truth is defined as the fundamental peak frequency of the `4.0 s` Hann-windowed Welch power spectral density of the paired 200 Hz physical accelerometer recording (higher torsional/second-bending modes above `7.0 Hz` may also be present; report the fundamental first lateral bending mode in `[2.0, 6.0] Hz`).
2. Group the 5 clips into the **3 distinct structural stiffness tiers** ordered strictly from lowest to highest fundamental natural frequency (`"tier_1_lowest"` < `"tier_2_middle"` < `"tier_3_highest"`, where trials recorded on the same structural stiffness state differ by `< 0.15 Hz`, whereas distinct stiffness tiers are separated by `> 0.25 Hz`). List clip IDs in lexicographical order (e.g. `["clip_01", "clip_03"]`) inside each tier.

### Output Format

Write `/workspace/answer.json` with the exact JSON schema:

```json
{
  "modal_frequencies_hz": {
    "clip_01": 0.0,
    "clip_02": 0.0,
    "clip_03": 0.0,
    "clip_04": 0.0,
    "clip_05": 0.0
  },
  "frequency_tiers": {
    "tier_1_lowest": ["clip_XX", "clip_YY"],
    "tier_2_middle": ["clip_ZZ"],
    "tier_3_highest": ["clip_AA", "clip_BB"]
  }
}
```

### Grading Requirements

Reward is strict binary `{0, 1}`:
- `"modal_frequencies_hz"` must contain exact keys `"clip_01"` through `"clip_05"` mapped to finite numeric frequencies in Hz, with `|pred - gt| <= 0.10` Hz (inclusive, evaluated directly on unrounded floating-point values against the same-trial 200 Hz physical accelerometer fundamental lateral modal peak) for **all 5/5** clips.
- `"frequency_tiers"` must partition `"clip_01"` .. `"clip_05"` into `"tier_1_lowest"`, `"tier_2_middle"`, and `"tier_3_highest"` (each a list of clip ID strings sorted in ascending lexicographical order), matching the ground-truth stiffness partition identically.
- **Reward = 1** if and only if all 5 modal frequencies and all 3 frequency tiers pass; **0** otherwise.
