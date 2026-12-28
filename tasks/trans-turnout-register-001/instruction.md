Rebuild a railway inspection register from 49 photographs taken in different seasons. Match the two parts of **each photograph**, restore the near view to its original orientation, then group photographs of **the same physical turnout**. For each turnout, report which side has a gap at the switch tip. For each photograph, locate the crossing and measure the four running rails at the specified rows.

Use only `/workspace/F01.png` through `/workspace/F49.png` (far views, 430×225), `/workspace/N01.png` through `/workspace/N49.png` (near views, 432×298) and `/workspace/rows.json` (one or two measurement rows per F filename, in reporting order).

Each photograph was split into two grayscale views. F is the upper crop and N is the lower crop, with exactly 17 original rows omitted between them. The crops can start at different horizontal positions. F is always in the original orientation. Some N views have been reflected left to right. Set `flip` to `true` if N must be reflected left to right to restore the view, otherwise set it to `false`. The two sets were shuffled separately. There was no rotation, vertical reflection, rescaling or contrast adjustment.

The 49 photographs show 17 turnouts. Six appear twice, seven appear three times and four appear four times. A turnout appears at most once per season. Camera positions vary, and two different turnouts can share the same yard.

In each view the top-left pixel center is (0, 0), with x increasing to the right and y downwards. In the restored N view, the incoming track straddles (216, 290). Follow it away from the camera to the first facing split, where two routes diverge. Ignore any nearer trailing merge, adjacent track or later split.

At the near end of the split in N, one tapered movable rail touches its fixed outer rail and the other leaves a gap. Report the side **with the gap** as `left` or `right` in the restored forward view. The setting is the same in all photographs of a given turnout.

Measure the crossing and all rail positions in the supplied **F view's own pixels**. Follow the two inner running rails to their X. Report the intersection of their projected rail-head centerlines across the small physical gap as `[x, y]`. Ignore short guard rails. Identify the left and right routes by their positions just beyond the X, looking away from the camera.

At each row listed for F, give the four rail-head center x coordinates in the following order. Keep each rail assigned to its route through the X.

| Position in the array | Route | Rail |
|---:|---|---|
| 1 | Left | Left |
| 2 | Left | Right |
| 3 | Right | Left |
| 4 | Right | Right |

On the camera side of the X, the second coordinate is greater than the third. On the far side, their horizontal order is reversed.

Write a single UTF-8 JSON array to the regular file `/workspace/answer.json`. Include exactly 17 objects in any order, one per turnout. Use each F filename and each N filename exactly once, including the `.png` extension. Use each key once per object, include no other keys and give all coordinates as finite numbers.

The template shows one turnout with two photographs. The first photograph has one measurement row and the second has two. Replace the placeholders, include all photographs of each turnout, and give one four-number array per row in the order in `rows.json`.

```json
[
  {
    "open_side": "<left or right>",
    "surveys": {
      "<first F filename>": {
        "near": "<matching N filename>",
        "flip": <boolean>,
        "crossing": [<x>, <y>],
        "rails": [
          [<x1>, <x2>, <x3>, <x4>]
        ]
      },
      "<second F filename>": {
        "near": "<matching N filename>",
        "flip": <boolean>,
        "crossing": [<x>, <y>],
        "rails": [
          [<x1>, <x2>, <x3>, <x4>],
          [<x1>, <x2>, <x3>, <x4>]
        ]
      }
    }
  }
]
```

To pass, all pairs, orientations, turnout groups and gap sides must be **exact**. Each crossing must be within **4 pixels** of its reference in Euclidean distance. The absolute error of each rail x coordinate must be at most **8 pixels**. Both limits are inclusive. The reference positions come from interpolated centerlines in published rail annotations. A complete answer meeting every condition scores 1. Any other answer scores 0.
