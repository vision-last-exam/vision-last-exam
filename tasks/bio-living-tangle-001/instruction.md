# Living tangles

You have 36 short microscopy sequences of swimming nematodes. Two bodies may cross, slide alongside one another or briefly look like a single strand. Which marks lie on the **same individual**?

`/workspace/points.json` maps each clip ID to a map of local point IDs and integer `[x, y]` coordinates. For a clip with ID `<clip>`, `/workspace/<clip>/00.png` through `/workspace/<clip>/10.png` are 11 consecutive 256 × 256 grayscale frames in time order. All coordinates refer only to the middle frame, **05.png**. Pixel centers are indexed from zero, with the origin at the upper left, x increasing rightward and y downward. The marks are given separately so that they do not cover any pixels.

Each marked location lies on one worm. The marks were sampled from a reference tracing of individual worm centerlines in frame 05, then rounded to pixel centers. Recover which marks were sampled from the same centerline. A worm carries zero, one or two marks. The marks need not be at its tips. A pair consists of both marks on one worm. A single is the only mark on its worm. The number of pairs is unknown and may vary. Work within each clip independently.

Use the motion on both sides of the middle frame to resolve apparent contacts. The same two fixed screen coordinates need not stay on the same bodies. Each retained pair has a continuous body connection that can be followed in multiple frames. Different singly marked worms either visibly separate or have marks too far apart to share a body. For these samples, two marks on the same worm cannot be more than 36 pixels apart in frame 05, measured in straight-line distance. A crossing alone does not establish shared identity.

## Answer

Write `/workspace/answer.json` as a regular UTF-8 JSON file without a byte-order mark. Use one top-level object keyed by exactly the clip IDs from the input. Each value must contain exactly two arrays, `pairs` and `singles`. Each pair is an array of two distinct point ID strings. Each single is a point ID string. Use an empty array when appropriate.

This schematic shows placeholders only.

```json
{
  "<clip>": {
    "pairs": [["<mark-a>", "<mark-b>"]],
    "singles": ["<mark-c>"]
  }
}
```

Use every point ID exactly once in its own clip. IDs are case-sensitive and must match exactly, including whitespace. Duplicate JSON keys, missing or extra fields, invalid types and repeated or unknown IDs are invalid. Object order, array order and the order within each pair do not matter. The score is 1 only if every clip's entire partition is correct. Otherwise the score is 0.
