# Auditing the single-rope diagrams

The assets are the original Vision Hard-Bench v6 renders. A closed polygon
of 240 vertices defines a single rope. The renderer places a capsule along
each edge and uses the same braided material throughout. This controlled
scene allows a topology check on the centerline without estimating a
crossing order from the images or relying on a model prediction.

Run `python audit.py` in this directory with NumPy and Pillow. Seed 16305
was recovered by matching the original generation records and projections.
The audit checks the trefoil, a crossing change and the figure-eight knot,
then rebuilds all eight curves. It intersects nonadjacent projected segments
and compares the two strands using interpolated height above the table and,
separately, inverse depth in the perspective image. It checks that the two
normalized brackets agree, compares each classification with the verifier
and checks all 240 projected vertices per image for the blue-grey rope
color against the warm wood. This last check tests registration only.

| Rope | Table crossings | Camera crossings | Bracket terms before lifting | Final terms |
| --- | ---: | ---: | ---: | ---: |
| 1 | 10 | 10 | 1 | 1 |
| 2 | 11 | 11 | 5 | 5 |
| 3 | 10 | 10 | 3 | 1 |
| 4 | 11 | 12 | 5 | 5 |
| 5 | 13 | 13 | 8 | 8 |
| 6 | 10 | 10 | 1 | 1 |
| 7 | 11 | 11 | 1 | 1 |
| 8 | 11 | 11 | 6 | 6 |

In rope 3, clearance adjustments reversed a planned crossing. At curve
parameters 91.236 and 157.398 the final heights are 0.313 and 0.513.
In the camera view the same strand passes over at both (1148, 650) and
(1164, 617) in pixels from the top left. Those crossings cancel by a
Reidemeister II move. The final normalized bracket is the constant 1.
The initial class request controls sampling only. Grading and the bundled
render script use the final geometry.

The reference solution uses the signed visit lists printed by the audit.
It computes a separate state sum by joining arc labels for each smoothing.
For these diagrams the finite crossing bound is sufficient to recognize
the unknot by the unit polynomial, as verified through 24 crossings by
[Tuzun and Sikora](https://arxiv.org/abs/2003.06724).

Run `python render.py` here with NumPy, Pillow and PyTorch to generate
the scene in a local `ropes/` directory. A CUDA GPU is recommended.
Hardware and library versions may change pixels. Only the original PNGs
are included in the solver environment.
