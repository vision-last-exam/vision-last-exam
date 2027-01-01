# Survey provenance and checks

Use Python 3.11 with laspy 2.7.0, NumPy 2.2.6, SciPy 1.15.3 and opencv-python-headless 4.12.0.88. Extract TUWIEN/train.las from FORinstance_dataset.zip in the Zenodo record cited in NOTICE. From the task directory run the following commands. Use a clean output directory to compare against the committed files.

```sh
python authoring/rebuild.py /path/to/TUWIEN/train.las --output /path/to/reconstruction
python authoring/controls.py
```

The LAS SHA-256 must be `9395980682dd05af61baae5c7380307e68f11eae99a18b45bbb0aa71cbed6ca9`. The full selection and scoring plan is in cohort.md. The survey has 7,568,844 returns. The only exclusion is the 3,045,880 returns assigned no tree by the source. The original annotators isolated trees with visible stems by iteratively removing neighboring points in CloudCompare, including separating interwoven crowns. See the [annotation protocol and Figure 5](https://arxiv.org/abs/2309.01279). The labels are expert interpretations of real measurements and some fine branch boundaries can be uncertain.

The public data are consecutive cross-sections with measured intensity and return count. A reconstruction can identify persistent stem cross-sections, link them along their local direction and propagate identity through branching 3D supports, revisiting gaps and crossing limbs in orthogonal views. The independent expert masks fix the target partition up to relabeling. The paper's 0.50 overlap criterion tolerates local boundary disagreements, and the stand-level target permits five missed trees. We maximize the count of eligible pairs instead of using the paper's height-ordered traversal.

## Quantization check

Only 852 of 2,247,071 cells contain more than one reference tree, affecting 3,228 returns. For each tree, count only pure cells as true positives and enlarge the union by all neighboring returns that share a mixed cell with it. If pure cells are identified correctly and mixed cells assigned to any represented owner, this gives a lower bound of 0.972826 on every tree's IoU. It establishes representational capacity and does not estimate actual solver performance.

The private PNGs store linear arrays in row order padded with trailing zeros. counts.png contains one count per occupied cell in public order. trees.png contains each individual return's expert label in the same grouped order. The verifier repeats each predicted label by its cell multiplicity and uses integer overlap comparisons before bipartite matching.

## Oracle and controls

The reference solver uses 70,192 private landmarks, selected systematically every 32nd pure cell within each expert tree. It assigns all occupied cells by 3D nearest landmark on the public survey grid. This annotation-assisted oracle checks that sparse manual tracing and geometric interpolation can represent all 115 trees. It is not a blind algorithm. Its median best IoU is 0.974831 and its lowest is 0.650667.

The controls use only the number of occupied cells for order and random labeling. Two further controls read the images and fit horizontal and full 3D centroid partitions. No reference labels enter these predictions.

Matched trees out of 115 were 0 for order, 0 for random assignment, 12 for horizontal clustering and 11 for 3D clustering.

## Sensitivity to uncertain boundaries

Run `python authoring/tolerance.py` to test a stronger error model. Let each occupied cell choose any one of the trees represented in an occupied cell whose center is at most r away. For tree i, count every one of its returns with a foreign tree in that radius as lost. Independently count every foreign return within r of i as added. Subtract losses from the intersection and add gains to the union. This is conservative even when a mixed cell cannot make all the worst choices simultaneously. The comparison uses a single consistent identity for each tree, up to an arbitrary permutation. Distances use the public 10 cm grid.

| Radius | Lowest IoU bound | Median bound | Trees guaranteed to clear 0.50 |
| --- | ---: | ---: | ---: |
| 0 cm | 0.972826 | 0.998953 | 115 |
| 10 cm | 0.875580 | 0.992089 | 115 |
| 20 cm | 0.690887 | 0.978655 | 115 |
| 30 cm | 0.448776 | 0.951909 | 114 |
| 50 cm | 0.186629 | 0.870681 | 103 |

Only tree 70 loses its guarantee at 30 cm, with four further misses still allowed. At 50 cm twelve trees lose the guarantee. The bound quantifies tolerance to local ownership decisions. It presumes that remote branches have been traced to the correct tree and cannot establish the uniqueness of a trace across a gap. The sampling and scoring plan predate these checks. Run `python authoring/stress.py` to check the parser, relabeling and exact acceptance boundaries.

## Chance control

For independent uniform guesses, a success must cover at least one of the six largest trees. Each has at least 256,719 returns. For any one tree and any fixed guessed label, the covered fraction is a sum of independent Bernoulli variables weighted by each cell's fraction of the tree. The weights sum to one and each is at most 88 / 256719. Expected coverage is 1 / 115, and IoU at least 0.50 requires coverage at least 0.50. Hoeffding's inequality and a union bound give a chance of at most `6 * 115 * exp(-2 * (0.5 - 1/115)^2 * 256719 / 88)` even before checking the other trees. Requiring every label to occur only decreases success in this experiment. The order and geometric controls above address more structured guesses.

## Controls for spatial shortcuts

Run `python authoring/geometry_controls.py`. Both methods predict labels from the public occupied cells alone. Only the final score uses the private masks.

1. Keep the 115 largest connected regions and assign smaller fragments to the nearest retained point in 3D. With 6, 18 and 26 neighbors this gives 14, 19 and 15 matches, respectively. The largest region jumps from 4.04% to 45.33% to 49.27% of the occupied cells. Allowing diagonal connections fuses unrelated crowns.
2. Locate likely stem positions by summing occupied cells over a vertical band, smoothing horizontally at 20 cm and picking successive peaks. Assign each point to the horizontally nearest peak. The table gives the number of matched reference trees. If the band is exhausted before finding 115 peaks, halve the exclusion radius for the remaining peaks. This happened at the 3 m setting in the first two bands. Heights are relative to the public grid origin.

| Lower-inclusive, upper-exclusive band | 1 m | 2 m | 3 m |
| --- | ---: | ---: | ---: |
| 0.5 to 2.5 m | 7 | 5 | 5 |
| 1.0 to 5.0 m | 6 | 4 | 6 |
| 0.5 to 9.5 m | 9 | 9 | 7 |

All runs use the same full stand and grading criteria.
