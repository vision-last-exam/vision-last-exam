`/workspace/A.png` and `/workspace/B.png` were taken in Husum, Germany (54.476987° N, 9.051664° E). A was taken on July 2 at 12:06 (UTC+02:00).

When was B taken? Write its date and time (UTC+02:00) to `/workspace/answer.json` as `{"timestamp":"MM-DD HH:MM"}`.

Use a single UTF-8 JSON object (at most 4096 bytes) with only this key and a zero-padded 24-hour timestamp. An optional YYYY- prefix is ignored. Score 1 if the date is within ±10 calendar days and the clock time is within ±60 minutes, inclusive. Compare them separately on a common leap-year calendar with no wraparound. Otherwise, including invalid or missing answers, score 0.
