# Public observation and tool-action log

Read only package instruction.md and workspace/input.mp4 plus map_01.png through map_08.png. Wrote scratch assets and workspace/answer.json.

Used local Swift AVFoundation and AppKit (scratch/extract.swift), Pillow and numpy. Video duration reported 183 seconds. Extracted 0 through 182 seconds at one-second intervals, inspected contact sheets at three-second intervals and larger selected scenes. Candidate maps inspected in contact sheets with preserved aspect ratios.

Initial AVAssetImageGenerator default tolerance caused repeated keyframe extraction. Parent supplied decoder-configuration correction; set requestedTimeToleranceBefore and requestedTimeToleranceAfter to zero and regenerated all samples. Earlier apparent repeated/frozen input observation is withdrawn. Exact-seek contact sheet scratch/exact.jpg shows motion through scenes. No input-quality defect established.

Drive 1 shows shopping center access lanes, CVS and Target, with turns around the parking area. Drive 2 shows a night arterial followed by a turn near a Ford dealer and a short access road. Drive 3 shows a daytime ramp, two left-turn junctions and an underpass. Relative segment proportions and curvature were judged visually. Candidate geometry can be difficult to distinguish under arbitrary rotation and scaling. Final choices are best-effort and uncertain, especially proportion-related distinctions. No ground truth, repository sources, external models or network consulted. Offline local tools were used by instruction; no claim of system-enforced offline isolation.

Exact-seek image-pair mean absolute RGB differences (timestamps seconds):
[
  [
    6,
    15,
    19.90001949317739
  ],
  [
    18,
    27,
    28.335803397382346
  ],
  [
    30,
    39,
    32.84586187691451
  ],
  [
    42,
    51,
    33.2951239209134
  ],
  [
    81,
    93,
    20.9882261208577
  ],
  [
    132,
    141,
    37.43471456418825
  ]
]
