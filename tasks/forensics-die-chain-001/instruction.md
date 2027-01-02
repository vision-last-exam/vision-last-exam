# Two links in a Roman die chain

A hand-cut die transfers the same engraved design to many silver denarii. A mint can replace either die while continuing to use its partner. Identify the two specimens that link the query to different pairings of dies.

In `/workspace/assets/`, `q_obv.png` and `q_rev.png` are the two sides of the query. Each candidate from `c01` through `c51` has the same two filename suffixes. Each pair of files represents one physical coin. All coins belong to one issue with a laureate head on the obverse and a horseman on the reverse.

The photographs show circular details of the struck interior. Each detail was independently rotated, converted to grayscale and contrast normalized. Black outside the circle is padding. Strike position, wear and lighting vary. There are no reflections introduced by processing.

Exactly one candidate was struck with the query's physical obverse die and a different reverse die. Exactly one other candidate was struck with its physical reverse die and a different obverse die. Identify both by their surviving engraving.

Write `/workspace/answer.json` as a single UTF-8 JSON object of at most 4096 bytes.

```json
{
  "obverse_match": "<candidate ID>",
  "reverse_match": "<candidate ID>"
}
```

Use two distinct lowercase candidate IDs, including the leading zero where applicable. Both values must match exactly for reward 1. Key order is immaterial. Missing files, invalid JSON, duplicate, whitespace-padded, extra or missing keys, and all other answers receive 0.
