## Task

Which bees are waggling five seconds into each clip? Trace the **whole run** in progress for each of them.

## Inputs

`/workspace/comb.mp4` contains seven consecutive 10-second excerpts, A through G, with no separators. Each has 600 frames at 60 fps, numbered locally from 0 to 599. The query is **frame 300** in each excerpt.

## Requirements

A run is one sustained burst of rapid side-to-side abdominal rocking as a bee advances. Mark when the rocking starts and stops, excluding the turn and walk back. Include every run underway at the query, once each, and no earlier or later bursts. Both ends of each target run are visible.

## Output Format

Write `/workspace/answer.json` as one JSON object with exactly the keys `A` through `G`. Each value is a list of runs in any order. Use five integers per run: `[first, last, x, y, heading]`.

- `first` and `last` are the local frames bounding the run, inclusive.
- `(x, y)` is the midpoint of the line from the bee’s body center at the start to its body center at the end. Pixels start at `(0, 0)` at top left; x increases rightward to 1279 and y downward to 719.
- `heading` is the direction of that line from start to end, in clockwise degrees from 0 to 359 (right 0, down 90).

Each run must have `0 ≤ first ≤ 300 ≤ last ≤ 599` and `first < last`. Use a regular UTF-8 JSON file up to 64 KiB with no duplicate keys. Booleans, floats and strings are not integers.

## Scoring

All runs must match one-to-one with no extras. Each boundary must be within 20 frames, the midpoint within 18 pixels (Euclidean distance), and the heading within 18° (circular distance) for that same bee. Bounds are inclusive. Every clip must pass for reward 1, otherwise 0.
