# Recover split newspaper articles from 31 cropped fragments

`/workspace/regions/` contains 31 lossless PNG crops of candidate article or column fragments from real 1900 Berlin newspaper page scans (Fraktur type). The region IDs `R01`–`R31` were shuffled and carry no page, order, or layout information; each file `Rxx.png` is a cropped piece of real print.

Each candidate crop outlines either a complete standalone article or one piece of an article that is continued in another candidate crop. Every split article consists of exactly two candidate crops:

1. an earlier piece (`article_head`) that ends in a column or page break, and
2. a later continuation piece (`article_tail`) that resumes the same article without a new headline.

Some candidate crops belong to standalone articles and must not appear in the output. For every split article, identify its ordered pair `[first_region_id, continuation_region_id]`. Use the running Fraktur text across crops to establish which fragments continue one another; no page layout or polygon coordinates are supplied.

Write `/workspace/answer.json` with this exact schema:

```json
{
  "chains": [
    ["<first_region_id>", "<continuation_region_id>"]
  ]
}
```

Requirements:

- Top-level object has exactly one key, `"chains"`, whose value is a JSON array.
- Each element of `"chains"` is a two-element array of region-ID strings `[first_region_id, continuation_region_id]`.
- Within each pair, the first ID is the earlier piece and the second ID is its continuation.
- Include every split article and no standalone article.
- Each region ID may appear at most once across all pairs.
- The order of pairs in the top-level array does not matter.
- Use only exact region IDs from `R01`–`R31`; do not add extra keys, comments, or fields.
