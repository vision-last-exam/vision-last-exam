# Count and localize the exposures in a real chronophotograph

`/workspace/chronophotograph.png` is a real historical gelatin-silver chronophotograph (3000×940 pixels) showing successive exposures of a flying heron on a dark plate. Every exposure is a separate light silhouette; a few are faint and one is partially cut by the left edge of the image. Ignore dust spots, scratches, and the dark plate texture.

Count every distinct bird exposure and write `/workspace/answer.json`:

```json
{
  "count": <integer>,
  "centers": [[<x>, <y>], ...]
}
```

Rules:

- `count` must equal the number of entries in `centers`.
- Include every distinct bird silhouette, including the partial one cut by the left edge; do not include dust specks or scratches.
- Each `[x, y]` is the approximate pixel center of one exposure's silhouette in image coordinates (origin top-left; x right, y down).
- List centers from left to right (non-decreasing x); every exposure must appear exactly once.
- Use integers or finite numbers; no extra top-level keys.
- One-to-one matching uses a ±60 pixel center tolerance, so any clearly central point on each silhouette is accepted.
