# Recover split newspaper articles from three consecutive 1900 pages

`/workspace/page_01.png`, `/workspace/page_02.png`, and `/workspace/page_03.png` are full-resolution scans of three consecutive pages of a German-language newspaper printed in Berlin in 1900. The text is set in Fraktur.

`/workspace/regions.json` lists 31 candidate article regions:

- `image_size` maps each page filename to its pixel dimensions `[width, height]`.
- `regions` contains objects `{"id": "...", "page": "page_XX.png", "polygon": [[x, y], ...]}`. The polygon is a closed sequence of pixel vertices on that page (nonzero winding; polygons may be concave, so rasterize the polygon itself rather than relying only on its bounding box).

Each candidate region outlines either a complete standalone article or one piece of an article that is continued in another candidate region. Every split article consists of exactly two candidate regions:

1. an earlier piece (`article_head`) that ends in a column or page break, and
2. a later continuation piece (`article_tail`) that resumes the same article without a new headline.

Some candidate regions belong to standalone articles and must not appear in the output. For every split article, identify its ordered pair `[first_region_id, continuation_region_id]`. Use the running text and page layout to establish which regions continue one another; region IDs were shuffled and carry no ordering information.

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
- Use only exact region IDs from `regions.json`; do not add extra keys, comments, or fields.