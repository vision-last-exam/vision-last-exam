# Track bacterial lineages through dense microcolony time-lapse clips

Five short real phase-contrast time-lapse clips of growing bacterial microcolonies are provided:

- `/workspace/assets/clip_01.mp4`, `/workspace/assets/clip_02.mp4`, `/workspace/assets/clip_03.mp4`, `/workspace/assets/clip_04.mp4`, `/workspace/assets/clip_05.mp4`
- Each clip is encoded at 1 frame per second. Frame index `k` is the k-th decoded frame (time `k` seconds), starting at 0. The number of frames and the 448x448 frame size are listed in `/workspace/assets/founders.json`.
- `/workspace/assets/founders.json` lists exactly four founder cells per clip with their frame-0 centroid coordinates in the delivered video's pixel grid: origin at the top-left pixel center, x rightward, y downward.

Each founder is a rod-shaped bacterium that grows, is displaced by the surrounding colony, and divides by binary fission; its daughters keep growing and may divide again within the clip. The colonies are crowded: rods touch, push and overlap, phase-contrast halos fuse, and a new septum appears between two collinear daughter rods. Background texture, out-of-focus blur and faint debris are also visible.

For every founder of every clip, follow its lineage from frame 0 to the last frame and report:

1. `division_count` - the total number of binary fission events in that founder's lineage, counted over transitions between consecutive frames inside the clip (a founder and all of its descendants are one lineage).
2. `first_division_frame` - the frame index at which that lineage first contains two cells, i.e. the first frame after its first division.
3. `final_descendants` - the number of cells of that lineage that are present in the last frame of the clip.
4. `final_centroids` - one `[x, y]` pair for every one of those surviving descendants in the last frame, in the delivered video pixel grid.

Each division turns one mother into exactly two daughters, so a lineage's cell count increases by exactly one per event. Cells that are not descended from the listed founders are not part of the answer.

## Submission

Write `/workspace/answer.json` as a UTF-8 regular file of at most 262144 bytes with this structure (values below are placeholders, not the answer):

```json
{
  "clips": {
    "clip_01": {
      "founders": {
        "F1": {
          "division_count": <integer>,
          "first_division_frame": <integer>,
          "final_descendants": <integer>,
          "final_centroids": [[<x>, <y>], [<x>, <y>]]
        }
      }
    }
  }
}
```

- Use exactly the clip names and founder ids listed in `/workspace/assets/founders.json`; no extra or missing clips, founders or fields.
- `division_count`, `first_division_frame` and `final_descendants` must be integers (JSON numbers without a fractional part).
- `final_centroids` must hold exactly `final_descendants` entries; the order of entries does not matter.
- Every coordinate must be a finite JSON number with `0 <= x < 448` and `0 <= y < 448`; no strings, booleans, nulls or non-finite values.

## Scoring

The reward is 1 only if every clip and every founder is exactly correct: `division_count` and `final_descendants` exact, `first_division_frame` within ±1 frame, and the reported final centroids admit a one-to-one matching onto the true descendants of that founder with Euclidean distance at most 8 pixels inclusive. Any wrong count, wrong frame, missing, extra or malformed entry scores 0; there is no partial credit.
