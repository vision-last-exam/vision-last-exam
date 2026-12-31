## Task

Reconstruct the 32 returns.

An oblique event camera recorded an air hockey puck making repeated returns at the lower end of a table. The silent video `/workspace/input.mp4` shows a fixed 640 × 272 crop at 100 frames per second. Each frame spans 10 milliseconds. Black and white are the two polarities of the last brightness change registered at a pixel during that interval. Gray means no event.

## Inputs

`/workspace/input.mp4`

A turn is the first frame in a return where the annotated puck center reaches its greatest downward image coordinate. The center is the midpoint of the puck's bounding box in the original full recording. Its horizontal position is measured from the left, with column centers numbered 0 through 639. Round to the nearest column, with half pixels rounded up.

## Requirements

The first section contains approaches A1 through A32. The second contains departures B1 through B40. Each fragment is eight consecutive frames long. There are no separators.

Each approach has exactly one matching departure. Eight departures come from other returns. The two sections were independently shuffled. For each matched pair, 9, 13, 17, 21 or 25 frames are missing between the two fragments. The lower-end turn occurs in that interval. Some returns also include a bank off the left side of the table during the missing interval, before the lower-end turn.

## Output Format

Write `/workspace/answer.json` as a JSON object with only the key `"turns"`. Its value must be an array of 32 rows in A1 through A32 order. Each row must contain four integers `[b, gap, tick, x]`.

- `b` is the matching departure number, 1 through 40. Use each number at most once.
- `gap` is the number of missing frames, one of 9, 13, 17, 21 or 25.
- `tick` is the turn's position among the missing frames, numbered 1 through `gap`. The last approach frame is tick 0 and the first departure frame is tick `gap + 1`.
- `x` is the turn's horizontal position, 0 through 639.

## Scoring

Reward is 1 only if all 32 matches and gap lengths are exact and every turn is within one tick and 11 columns of the recorded values, inclusive. Otherwise reward is 0.
