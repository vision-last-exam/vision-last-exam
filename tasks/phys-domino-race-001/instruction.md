Analyze `/workspace/input.mp4`, which introduces a five-track physical domino race and captures the opening portion of the run from a fixed overhead camera.

Five color-coded tracks (`pink`, `blue`, `yellow`, `orange`, and `green`) are triggered simultaneously from the white `START!` disk and propagate through multi-level bridges, ramps, stacked domino structures, stick chains, and marble chutes toward the checkered finish line. The recording stops partway through the race before any track reaches the finish line.

Determine the exact complete finishing order of all five tracks from 1st place (first to cross the checkered finish line) to 5th place (last to cross the checkered finish line).

Write the result as UTF-8 JSON to `/workspace/answer.json` with this exact structure:

```json
{
  "ranking": ["<1st>", "<2nd>", "<3rd>", "<4th>", "<5th>"]
}
```

Requirements:
- The JSON root must be an object with exactly one key, `"ranking"`, and no extra or duplicate keys.
- `"ranking"` must be a 5-element JSON array containing each of `"pink"`, `"blue"`, `"yellow"`, `"orange"`, and `"green"` (lowercase strings) exactly once, ordered from 1st place to 5th place.
- Standard JSON only (no `NaN`, `Infinity`, or non-string entries).
- An exact match across all five positions is required; any swapped pair, missing or repeated color, extra key, or malformed JSON is rejected.
