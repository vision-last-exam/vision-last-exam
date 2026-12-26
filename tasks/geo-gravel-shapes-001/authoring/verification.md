# Gravel outline verification

## From annotations to reference answers

The audit checks the SHA-256 hashes of the five source photographs and their five instance masks, then compares the decoded photographs with A–E. All ten hashes and all five RGB arrays matched. The source is [ImageGrains 2.0 v2](https://doi.org/10.5281/zenodo.17866827). See [NOTICE](../NOTICE) for attribution.

The independent search includes 71 non-border instances with visible area in [625, 18000) pixels. It keeps labels with multiple components, using their largest outer contour for comparison. An earlier single-component search used 67 candidates. Neither search is available to a solver in the task container.

For each candidate, the audit samples 384 points along its perimeter, keeps harmonics from −11 to 11 by direct projection, resamples the smoothed curve at 192 points and normalizes its scale. Circular correlation considers both mirror states and all starting offsets. The complex phase gives the angle. The code reads the target IDs and poses for comparison only after ranking candidates. The largest winning distance was 0.01559 or less. The smallest runner-up distance exceeded 0.0684. Without smoothing, cast 18 incorrectly ranked a grain in B ahead of the source in E.

All 18 recovered photograph IDs, rounded visible-area centroids and mirror flags matched. Maximum circular angle error was 0.877°. A separate rendering check uses the recorded transformations, 256 perimeter samples, Fourier projection, fourfold rasterization and block averaging. All 18 casts matched pixel for pixel. The closest two target centers in the same photograph are 22.67 pixels apart, so no center can fall inside both 11-pixel acceptance disks.

## Blind answers and scoring

Each of three separate GPT-6.3 Astra High sessions used an offline Docker workspace with image inspection and code execution. The inputs were the instruction and 23 PNGs. Each answer completed and passed schema validation. The three runs shared the original Harbor task checksum
`7e830cf4de87602d36bb507176d4e18c3a73c92eb52e168f57b3f374f0c585d3`.
Reviewer files and attribution were added later. The instruction, agent environment, reference, and grader were kept byte-identical.

| Trial | Correct centers | Correct poses at those centers | Wrong photograph | Same photograph, wrong center | Missed casts |
|---|---:|---:|---:|---:|---|
| 1 | 11 | 11 | 6 | 1 | 2, 6, 8, 10, 11, 13, 18 |
| 2 | 11 | 11 | 6 | 1 | 1, 2, 6, 10, 11, 16, 18 |
| 3 | 14 | 14 | 3 | 1 | 1, 5, 6, 11 |

Doubling or quadrupling the location tolerance did not recover any misses. Trial 3 would pass if the location minimum were lowered from 15 to 14. Casts 6 and 11 were missed every time. The task was selected during development, so 0/3 is a description of these runs only.

## Further checks and limitations

The 34 cases in [replay.py](replay.py) include the reference, three saved answers, malformed or missing submissions, repeated locations, transposed coordinates, circular angle wraparound, mirror errors and both sides of the thresholds. A constructed answer with exactly 15 correct locations and 12 correct poses at 11 pixels and 22° passes. Moving the locations to 11.01 pixels or turning the poses to 22.01° fails.

[trials.json](trials.json) stores the submitted arrays and three retrospective controls. The script rescores these arrays. Only the blind array contains independent model attempts.

- **Source reconstruction** reached 18 locations and 18 poses using hidden masks. This establishes annotation consistency.
- **Manual candidates** reached 8 locations and 8 poses in the best of three scoring variants. After seeing the answers, a reviewer traced 43 candidate shapes on the photographs. A search varied local position, scale, reflection and rotation against image gradients, then assigned distinct candidates across casts.
- **Post-hoc combination** reached 15 locations and 15 poses by voting across the three blind answers. Agreement required the same photograph and mirror state, with locations within 22 pixels and angles within 44°. Ties used whole-answer agreement followed by mean image-edge alignment. The rule was designed after inspecting the results. This combines information from multiple answers and cannot count as another blind run.

No independent human solve of the full sheet is claimed. The reference script writes a known answer. Neither the oracle nor the source-mask check establishes unaided human performance.
