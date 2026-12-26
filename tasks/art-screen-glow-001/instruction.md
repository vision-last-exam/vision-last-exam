Two silent recordings show the light cast by an off-camera screen. For each recording, name the movie and give the playback position of the source at the first recorded frame.

1. **q1** — `/workspace/01.mp4`. Identify the film and report seconds from the beginning of the feature as played, including its opening logos.
2. **q2** — `/workspace/02.mp4`. Identify the film being advertised and report seconds from the beginning of the specific teaser as played. Use the teaser's clock, not the feature's clock.

Use the two recordings alone. No external lookups, candidate list or reference library are available. The two recording clocks both start at zero. The requested offsets are on the source clocks.

Write a single UTF-8 JSON object to `/workspace/answer.json` using this structure. Replace both example titles and numbers.

```json
{
  "q1": {"title": "<film title>", "start_s": 123.45},
  "q2": {"title": "<film title>", "start_s": 6.78}
}
```

Use exactly the keys shown, with no duplicate keys. Give one full movie title per question in English or Chinese, including the subtitle or installment when applicable. Omit commentary, release years and trailer labels. Titles must be 1–256 characters. The verifier accepts listed title variants after Unicode NFKC normalization and case folding. It ignores whitespace, colons, periods, commas, hyphens, en and em dashes, apostrophes, double quotes and Chinese book-title brackets. Use finite, nonnegative JSON numbers for seconds. The answer file must be at most 8 KiB.

Both titles must match and **both** start times must be within **0.50 seconds** of their respective reference values, inclusive. The reward is 1 if all four checks pass and 0 otherwise.
