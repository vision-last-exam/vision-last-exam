# What the mineral seeds tell the reader

Run `python3 -B authoring/seed-sensitivity/replay.py` from the task directory with NumPy and OpenCV for Python. The script prints the counts, fitted squared radii and original judge scores. It exits with an error if the result differs from [expected.json](expected.json). It reads the packaged key, seed mask and archived prediction. These are retrospective checks, with no new blind trials.

Registration lets a reader follow the same location as the stage rotates. A seed gives the phase at that location. The remaining question in field B is where to stop extending a quartz label into adjacent pale material. In the [archived xhigh answer](../astra-xhigh/answer.json), 647 of 660 scored quartz sites were found. The answer also assigned quartz to 760 alkali feldspar and 11 hornblende sites. Those extra calls reduced quartz IoU to 0.4521.

**Petrographic evidence.** The [dataset authors](https://zenodo.org/records/21704195) identify quartz and feldspar as a high-confusion pair. [Yang, Zhu & Jiang (2026 preprint, pp. 3 and 17)](https://doi.org/10.21203/rs.3.rs-9405252/v1) describe overlapping first-order grey and white interference colours. They use cues including feldspar texture and undulose extinction in quartz. This task supplies three crossed-polarizer angles (0°, 30°, 60°) plus plane-polarized light. In a separate application, [Acevedo Zamora & Kamber (2023)](https://www.mdpi.com/2075-163X/13/2/156) compared optical mineral maps with SEM–EDX mineralogy and reported reduced map fidelity where quartz and feldspar colours overlap. That comparison concerns different rocks. The reference here remains the published geologist-reviewed mask.

**How far can a spatial rule get?** I assigned each scored site to its nearest quartz seed centre and tested a distance cutoff. The following are retrospective upper bounds for these specific rules. I used the reference to choose the cutoffs.

| Field B diagnostic | Best quartz IoU | Meets 0.70 for quartz? |
|---|---:|---|
| One radius for all 12 seeds, keeping the xhigh hornblende prediction fixed | 0.6009 | No |
| One radius per nearest-seed region, using seed locations alone | 0.6856 | No |
| One radius per region, keeping the xhigh hornblende prediction fixed | 0.7515 | Yes |

In the last case, assigning the remaining sites to alkali feldspar yields a B mean IoU of 0.8530. Keeping A unchanged, that reconstructed answer passes the [original scorer](../../tests/judge.py). This shows how much the spatial prior can help once hornblende is located. It took access to the key to fit these radii. The archived blind answer and its failure stand unchanged.

## Checking the upper bounds

For B, sort the twelve centres of the 5 × 5 quartz marks by row and then column. This matches their connected-component order in this image. Sample at (4c + 2, 4r + 2). The first centre wins a distance tie. When reserving hornblende, exclude every site predicted as 8 before counting hits and false positives. All 660 true quartz sites remain in the denominator, even if excluded. Unscored sites have no effect on fitting or scoring.

Each region allows an empty disk (−1) and every distinct squared distance among eligible scored sites. Equal distances enter together. Pool the sites for the shared cutoff. For a proposed IoU of n/d, maximize d × TP − n × FP independently in each region. The target is attainable exactly when the sum of maxima reaches n × 660. The script updates the ratio to TP / (660 + FP) until equality holds, certifies the bound with integers and checks the reconstructed mask. This bound applies only to the tested family of disks.

| Rule in table order | True positives | False positives |
|---|---:|---:|
| One radius with hornblende fixed | 527 | 217 |
| Separate radii using seed geometry alone | 482 | 43 |
| Separate radii with hornblende fixed | 505 | 12 |

For the two cases with fixed hornblende the script calls the original judge on the full grids. The phase order in the report is 2, 3, 4, 5 for A and 4, 5, 8 for B. Each phase needs IoU ≥ 0.70 and each field needs a mean ≥ 0.85. The archived A and B means are 0.930748 and 0.534648. The fitted example demonstrates the value of spatial information. It cannot establish how reliably a trained reader could choose boundaries without a key.
