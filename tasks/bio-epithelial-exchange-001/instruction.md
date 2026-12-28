# The vanishing neighbor

A microscopy movie of a living epithelium comes with anonymous cell locations and a separate log of distances between pairs of cells. Reconnect these records to reconstruct the complete junction rings around 22 focal cells as the sheet deforms.

The 32 grayscale fluorescence images in `/workspace/frames/00.png` through `31.png` are consecutive observations. Bright ridges mark cell boundaries. Coordinates are zero-based integer `[x, y]` pixel locations measured right and down from the top left.

## Inputs

In `/workspace/probes.json`, two tables describe the **same set of cells**. The correspondence between tables has been lost.

- `points` lists anonymous observations `[frame, x, y]`. Every indexed cell occurs exactly once in this list.
- `pairs` partitions the indexed cells into disjoint pairs. Each entry has two arbitrary cell IDs in `ids` and three integers in `squared_distances`. Every ID appears in exactly one pair. The order of the records is unrelated to the order of the points.

Each distance record covers **three consecutive movie frames** s, s + 1 and s + 2, in that order. Its first frame s is unknown and can differ between records. Multiple records may have the same s. In frame s, the second cell's x coordinate is at least 8 pixels greater than the first cell's, and the Euclidean distance between them is at most 96 pixels. These ordering and distance conditions apply only at s. The cells in a pair need not touch.

In both tables, a cell's position is its rounded interior centroid, or a nearest interior pixel if needed. Given positions `[x, y]` and `[u, v]` of the two cells in the same frame, the value for that frame is `(u - x)^2 + (v - y)^2`. Neither anonymous observation has to occur during the pair's three frames.

All indexed cells persist throughout the movie. Many cells in view are unindexed, but all cells needed for the answer are indexed.

Each entry in `queries` gives a point `A_last` inside a focal cell **A** in **frame 31** and three time windows. Identify A and follow that same cell throughout the movie.

## What to reconstruct

Consider every three-way junction on A's perimeter. Call the other two cells at this junction C and D. Follow the boundary shared by C and D away from A to the **next** three-way junction. Call the third cell there B. Record the triple `[C, D, B]` using the catalog IDs.

The **ring** is the full collection of these triples, one per junction on A. Include every junction even if it appears unchanged between windows. A boundary is a shared segment. A single point of contact does not count. In each requested window the junctions have three incident cells, A, C, D and B are distinct within each observation, and each unordered C/D pair occurs once per ring. The same B can occur in multiple triples.

Each window `[first, last]` includes both endpoints. Its ring is constant throughout that interval, so report it once. Use the sequence to resolve faint boundaries. No transition times between windows are requested.

## Output

Write a regular UTF-8 JSON file to `/workspace/answer.json`, without a BOM. Use exactly the query IDs as keys, each once. Each value must contain exactly three fields.

- `A` is the focal cell's ID.
- `rings` is a list of the three complete rings in the supplied window order. Within a ring the triples can be listed in any order. The first two IDs of a triple can be swapped, but the third ID must stay attached to its pair.
- `starts` maps **every distinct ID used in this query**, including A and all the IDs used anywhere in its three rings, to the **first movie frame s of that ID's distance record**. Use an integer from 0 through 29, inclusive. Include each of these IDs once and no others, even if its distance record lies outside the queried windows. Both cells in a pair have the same s. Do not add a cell solely because it is the partner of a cell used in the answer.

The shape example uses fictitious IDs, shows only one triple per window and uses negative placeholders for the integers. Replace every placeholder and supply each complete ring.

```json
{
  "<query ID>": {
    "A": "<focal>",
    "rings": [
      [["<flank one>", "<flank two>", "<far>"]],
      [["<flank one>", "<flank two>", "<far>"]],
      [["<flank one>", "<flank two>", "<far>"]]
    ],
    "starts": {"<focal>": -1, "<flank one>": -1, "<flank two>": -1, "<far>": -1}
  }
}
```

The score is 1 only if all identities, all rings and all start frames are correct for every query.
