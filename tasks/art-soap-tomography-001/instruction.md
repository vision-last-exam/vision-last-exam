# Overhead Soap Pouring to Vertical Cross-Section Matching

You are given **10 silent overhead videos** (`clip_01.mp4` through `clip_10.mp4`) and **18 standardized grayscale images** (`bar_A.png` through `bar_R.png`) in `/workspace/`.

## Background & Geometry

Each video shows a single maker building a stratified cold-process soap loaf from directly **overhead** (`(x, y)` plane), sequentially depositing colored soap batter layers from the **bottom (`z = 0`) to the top (`z = H`)** of a rectangular loaf mold using pouring, piping bags, dividers, textured scrapers, comb tools, and/or solid soap rods. Every video is accelerated uniformly in time and **truncated strictly before unmolding and wire-cutting**.

After curing, the loaf is sliced vertically perpendicular to the long axis (`x`), revealing a 90-degree orthogonal **`(y, z)` interior bar cross-section**. The 18 candidate images (`bar_A.png`–`bar_R.png`, `320×320`, 8-bit grayscale `L`, standardized to matching global mean and standard deviation) show upright raw interior bar faces tightly cropped to the soap surface with no post-cut painting or stamping (note: a loaf may be poured either bottom-up or upside-down inside the mold, so a vertical 180° flip between pour order and upright display orientation is possible):

- **Exactly 10** of the 18 images are the true wire-cut reveals corresponding to `clip_01.mp4`–`clip_10.mp4` (one-to-one).
- **The other 8** images are hard distractors (decoys) from other stratified or swirled loaf-mold soaps made by the same maker.

## Your Task

For each clip `clip_01` through `clip_10`, mentally integrate the full sequence of overhead pouring, piping, scraping, divider, and embed operations to predict its resulting vertical `(y, z)` cross-section, and assign each clip to a **distinct** candidate bar ID in `bar_A`–`bar_R`.

## Output Format

Write your final answer to `/workspace/answer.json` as a JSON object with a single top-level `"matches"` object mapping each of the 10 clip IDs (`"clip_01"`–`"clip_10"`) to 10 **distinct** bar IDs (`"bar_A"`–`"bar_R"`).

Illustrative format example (placeholder values, not the answer):

```json
{
  "matches": {
    "clip_01": "bar_D",
    "clip_02": "bar_H",
    "clip_03": "bar_J",
    "clip_04": "bar_L",
    "clip_05": "bar_N",
    "clip_06": "bar_O",
    "clip_07": "bar_P",
    "clip_08": "bar_Q",
    "clip_09": "bar_D",
    "clip_10": "bar_H"
  }
}
```

Note that in your actual submission, all 10 assigned bar IDs must be **strictly distinct** (no duplicates).

## Scoring

Exact strict all-or-nothing reward: **`1`** only if the JSON is valid, contains exactly the 10 keys `clip_01`–`clip_10` mapped to 10 distinct values from `bar_A`–`bar_R`, and all **10/10** matches are correct; otherwise **`0`**.
