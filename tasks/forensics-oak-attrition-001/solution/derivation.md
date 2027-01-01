## Trace the same wood through a conservation treatment

The archive supplies independent specimen identifiers. Here is one way to reason with the images alone. It combines registration and explicit visual observations. The solution code contains the latter as point annotations, not as a list of answers.

1. Compare the wet and dry texture fields in the common viewing convention. In addition to large gaps, look for where the dense vessels form rows and for the slopes of the rays cutting across them. Reduce by two in each dimension. Subtract a Gaussian-smoothed version at scale 3 from one at scale 0.7. Divide by local RMS with a small noise floor. Normalize each section to unit energy. Evaluate **positive** peak inner product over horizontal and vertical shifts up to 16 reduced pixels. This is an empirical local contrast score. There is no assumption that wet and dry intensities are linearly related.
2. Reserve one unmatched Y within the named group by assigning a dummy row there with equal score for the five positions. Maximize total agreement without reusing any image. That lets the other 35 post-treatment records rule out impostors. The five air-dried slots receive M04, M23, M25, M35 and the dummy. **The initial assignment is wrong** about which is missing. Its provisional match for M25 is Y05. Its unused real section Y24 is in fact best correlated with M25 among all 39 M sections. Consider the whole group before committing.
3. At original display size, locate a check entering through the bottom edge on the left side of the block. In MRI this looks like a bright thin thread rising across the annual bands. In post-treatment CT an open check is dark. Follow across bands, avoiding dark space between two bands. For reproducibility these are example pixel landmarks, with origin at top left.
   
   | Wet frame | Observation | Dry frame | Observation |
   | --- | --- | --- | --- |
   | M04 | x ≈ 199 at y ≈ 430, strong nearly vertical thread | Y27 | x ≈ 205 at y ≈ 420, steep slit |
   | M23 | x ≈ 215 at y ≈ 456, inclined and fairly long | Y18 | x ≈ 231 at y ≈ 437, one of two open checks |
   | M25 | x ≈ 226 at y ≈ 454, short fine oblique trace | Y24 | x ≈ 231 at y ≈ 443, widened wedge opening downward |
   | M35 | no comparable thread | Y05, Y26 | no long check at this edge. Y05 has a major opening **from the right**. |

4. Retain just the binary observations from that table. Reassign the four shortlisted M frames to the five Y frames within the same check class. Here are the inner products rounded to four places.

   | | Y05 | Y18 | Y24 | Y26 | Y27 |
   | --- | ---: | ---: | ---: | ---: | ---: |
   | M04 | .0578 | .0494 | .0379 | .0502 | .0740 |
   | M23 | .0524 | .0495 | .0391 | .0453 | .0513 |
   | M25 | .0587 | .0452 | .0445 | .0443 | .0467 |
   | M35 | .0467 | .0356 | .0349 | .0641 | .0484 |

   The angularly steep crack and the texture score agree on M04–Y27. Keeping M23–Y18 and M25–Y24 gives about .0940 compared with .0843 for the exchange. Of the two sections without a deep basal check, M35 favors Y26. The result leaves Y05 unpaired. The check observation is an interpretation of these images, not a rule that drying can never create a new crack. The reference does not rely on that assumption.

## Independent evidence

In [CuTAWAY](https://doi.org/10.5281/zenodo.16535166), read Oa-Air-1 to Oa-Air-5 in samples.pdf. The CT volumes in cubic millimetres and the two corresponding records are:

| Specimen | Before | After | M | Y |
| --- | ---: | ---: | --- | --- |
| C02-Dg07 | 36861 | 15458 | 35 | 26 |
| C02-Dg08 | 35287 | 15048 | 23 | 18 |
| C02-Dg09 | 35091 | 14040 | 25 | 24 |
| C02-Dh02 | 35401 | 18107 | 04 | 27 |
| C02-Dh06 | 34195 | 16568 | absent | 05 |

All C02 oak identifiers are used. The five queried records are an entire named treatment group. The pre-treatment X-rays, useful to audit the archive, are deliberately not supplied to the solver. All 40 identifiers are present in each X-ray archive, but C02-Dh06 is not in the MRI ZIP. This says nothing about whether it was originally scanned. A separate check parses the original central directory entries again and verifies correspondence with all 79 published images by direct comparison to the decoded TIFF crops.

The registration settings were explored during development, on this collection. A grid of four scale pairs, three texture representations, four shift bounds and three contrast conventions tests 144 versions of the automatic assignment, enforcing the known constraint on the missing record. None gives all five requested entries. The maximum is three. Fourteen identify the correct set of four wet sections and 17 place the missing record correctly. Using the six indicated visual observations with the registration yields the complete result in six settings, including the example above, where the other 35 blocks match too. This is a demonstration of feasibility and sensitivity on these data. It does not certify uniqueness from contrast alone or cover all nonrigid matching algorithms.

To reproduce with Python, NumPy, SciPy and Pillow, put the original three ZIPs and samples.pdf together in SOURCE and run from the task root.

    python authoring/build.py SOURCE rebuilt
    python authoring/confirm.py SOURCE
    python solution/infer.py environment/assets
    python authoring/audit.py environment/assets
