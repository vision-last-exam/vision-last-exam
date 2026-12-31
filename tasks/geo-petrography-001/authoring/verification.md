# Verification of the two phase maps

## Source and reference

The source archive contains Charnockite-2 (A) and Amphibolite-Schist-3 (B) in the validation split. The task uses the published phase labels unchanged. The authors describe SAM-assisted annotation with review and correction by geologists. Each field has one shared semantic mask across registered views. Our checks establish fidelity to those labels. We did not perform a new petrographic identification.

The selected JPEGs match the source byte for byte. The source check used ZIP directory CRCs for the selected members, SHA-256 for the two masks and eight photographs, and the CSV class fractions (maximum absolute discrepancy below 0.00000035). The member names for the palette masks end in `_1.png`. The independent implementation reads palette indices directly and uses SciPy connected components and Euclidean distances. The generator uses OpenCV. All 92 seed placements and all 163,840 grid entries agree, including unscored positions.

| Field | Seeds | Scored samples | Counts by reference ID |
|---|---:|---:|---|
| A | 38 | 37,397 | 2 = 7,327, 3 = 10,805, 4 = 8,829, 5 = 10,436 |
| B | 54 | 25,167 | 4 = 6,474, 5 = 660, 8 = 18,033 |

## Verifier and solutions

The oracle writes the reference map. A separate illustrative solution uses the visible views and seed images at execution time. Its hand-drawn polygons for A and brightness and seed-distance rules for B were developed with access to the reference. It reaches mean IoUs of 0.8589 and 0.8906 respectively. No independent human solve is claimed.

The replay script checks the actual verifier on 27 inputs, including three saved trials. Filling ignored positions is harmless. Nearest-seed assignment, a single majority class and a phase swap fail. Missing 198 out of 660 quartz points with all other labels correct yields exactly 0.70 and passes. Missing 199 fails. A separate case with B IoUs of 0.85, 0.70 and 1.00 passes. One more missed feldspar point moves the mean below 0.85 and fails.

## Fixed-version blind trials

GPT-6.3 Astra High ran in three separate offline Docker workspaces with search disabled. The JSON files preserve the output values with standardized whitespace. Replaying them uses the unchanged verifier. Field A passed in every trial. In field B the small quartz class makes false positives costly.

| Trial | Mean A | B alkali feldspar | B quartz | B hornblende | Mean B | True quartz hits | False quartz calls |
|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | 0.900590 | 0.203173 | 0.2578125 | 0.945069 | 0.468685 | 660 | 1,900 |
| 2 | 0.919572 | 0.693253 | 0.368304 | 0.946840 | 0.669466 | 660 | 1,132 |
| 3 | 0.925811 | 0.798857 | 0.520646 | 0.958843 | 0.759449 | 580 | 454 |

## Retrospective sensitivity

All three answers called the same 439 scored B feldspar samples quartz. The two largest eight-connected clusters of shared errors cover 241 and 110 samples. Their inclusive sample-center bounds in original pixels are x 890–1014, y 346–390 and x 578–626, y 710–774. Both are in a reference component with a seed at (381, 695). Connected components can span multiple grains. They are linked to the seed through narrow passages. Requiring a path at least three pixels from any different label would disconnect both.

| B scoring mask | Trial 1 mean | Trial 2 mean | Trial 3 mean | Full passes |
|---|---:|---:|---:|---:|
| Published reference | 0.4687 | 0.6695 | 0.7594 | 0/3 |
| Ignore 241 shared errors | 0.4802 | 0.6970 | 0.8174 | 0/3 |
| Ignore 110 shared errors | 0.4737 | 0.6813 | 0.7829 | 0/3 |
| Ignore both clusters | 0.4862 | 0.7119 | 0.8541 | 1/3 |

These exclusions were selected after inspecting the answers. They measure score sensitivity only. The submitted task retains every original scored position. Agreement among runs of one model provides no independent evidence of a labeling error.

A separate retrospective experiment changed only trial 3 predictions. Reassigning B quartz predictions more than 64 original pixels from the nearest quartz seed center to alkali feldspar raised the B mean to 0.8849. This illustrates how a spatial prior can help. It is a development observation, outside the blind results.
