# Locate the white cabochons inside the oval medallion

The image `/workspace/medallion.png` is a real, lossless 1020×440 crop of an ornate historical music box (gilt metal, enamel, and semi-precious stones). The raised gold oval border encloses a medallion containing several **white/cream hemispherical cabochons** mounted in round gold settings. Other white domes lie outside the oval border and must be ignored.

Find every white/cream hemispherical cabochon strictly inside the gold oval border and write `/workspace/answer.json`:

```json
{
  "count": <integer>,
  "centers": [[<x>, <y>], ...]
}
```

Rules:

- `count` must equal the number of items in `centers`.
- Each `[x, y]` is the approximate pixel center of one white/cream hemispherical cabochon in the image coordinate system (origin top-left; x to the right, y downward).
- Include only cabochons strictly inside the raised oval border; do **not** include white domes outside the oval, metal beading, enamel, or colored stones.
- List centers in any order; every cabochon must be represented exactly once.
- Use integers or finite numbers; no extra top-level keys.
- Matching is one-to-one with a ±15 pixel center tolerance.
