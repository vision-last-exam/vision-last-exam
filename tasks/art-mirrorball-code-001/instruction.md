# Count the hemispherical bosses on a real TLV bronze mirror

`/workspace/tlv_mirror.png` is a real 1800×1800 lossless crop of a historical Chinese bronze TLV mirror. The crop shows the large central knob inside a square frame, a ring of small hemispherical bosses within that square frame, and a further group of small hemispherical bosses outside the square frame.

Count the **small hemispherical bosses** (the raised dome-shaped "nipples", excluding the single large central knob) and write `/workspace/answer.json`:

```json
{
  "inside_square": <integer>,
  "outside_square": <integer>,
  "total": <integer>
}
```

Rules:

- `inside_square`: small hemispherical bosses located inside the square frame (within its decorated border ring, including the bosses at the square's inner corners).
- `outside_square`: small hemispherical bosses located outside the square frame but still visible in this crop.
- `total`: must equal `inside_square + outside_square`.
- Do **not** count the single large central knob, the square frame corners themselves, inscriptions, TLV motifs, or the outer scalloped/cloud border patterns.
- Top-level object must have exactly these three keys; all values must be integers; no duplicate keys or extra keys.
