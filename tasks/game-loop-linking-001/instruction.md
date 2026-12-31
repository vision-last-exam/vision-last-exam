The high-res image shows 5 entangled closed 3D braided nylon loops (all identical dark charcoal material), labeled A, B, C, D, E at one clasp each. Determine the EXACT unsigned topological Gauss linking number |Lk| (integer >= 0) for all 10 pairs: AB, AC, AD, AE, BC, BD, BE, CD, CE, DE.

The image is at `/workspace/knots/link5_01.png`.

Write `/workspace/answer.json` as a UTF-8 JSON object with the following structure. Replace each `<int>` with a nonnegative JSON integer. Use the exact keys shown, in any order, with no duplicate or extra keys at any level.

```text
{
  "ultra_5loop_links": {
    "link5_01": {
      "AB": <int>, "AC": <int>, "AD": <int>, "AE": <int>,
      "BC": <int>, "BD": <int>, "BE": <int>,
      "CD": <int>, "CE": <int>, "DE": <int>
    }
  }
}
```

The reward is 1 only if all ten values are exactly correct. Every other submission scores 0, including missing or invalid JSON, booleans, strings, decimals and numbers in exponent notation.
