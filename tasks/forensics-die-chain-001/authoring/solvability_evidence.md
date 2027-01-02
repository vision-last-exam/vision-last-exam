# Two links in a Roman die chain

## Solvability Reason

The query and 51 candidates come from the same issue. Broad profiles repeat across dies. Compare the spacing of the small cuts around the ear and mouth on the obverse and the narrow triangular gap below the central diagonal ridge and the adjoining short return on the reverse. The reference registers each impression by a single similarity transform, then compares local changes in edge direction. The catalogue mates rank first on both sides, including after quarter-turns of the query. Each answer is a discrete specimen ID.

![Query with the two leading registered strikes and the restored competitor](evidence_crops.png)

## What changed after #769

The old development procedure dropped a competitor that beat the mate on a preliminary reverse comparison. The archived development grid at offsets (−0.16, +0.15) and width 0.33 put development c09 ahead of c28. The cached reverse for that slot identifies RO-00808, now c42. The whole source pool is present here, including all eleven objects missing from the submitted version. The old margins and candidate labels do not transfer to this build.

Before scoring this build, we fixed the following rules and recorded [every decision](eligibility_audit.json). We retained the original query RO-00801. The [freeze manifest](freeze.json) covers the instruction, decisions, key and every PNG. It supports change detection and is a local record, without an external timestamp.

1. Take every record with exact CRRO type URI ending in /rrc-361.1c across the nine cached RRDP publication tables. All 3,192 occur in tab5.csv. Record numbers are one-based CSV records including the header. Of these, 2,634 lack a canonical URI and 506 have a URI outside the two named collections.
2. Keep all 39 ANS and 13 DNB objects. All have distinct canonical URIs, two die IDs attributed to rschaefer, a pair of decodable images and the applicable image rights. ANS images carry the Public Domain Mark in individual XML records. The [DNB notice](https://www.denieuweschatkamer.nl/en/money-collection/exhibition-and-online-collection/copyright-notice-using-the-nnc-database-or-database-images) permits these photographs of public domain coins. See [credits](../NOTICE) and [provenance](provenance.json). No size, wear, flan, perceived difficulty or repeated-die filter applies. Even the 476 × 459 obverse is included. No cap was needed.
3. Sort non-query URIs, shuffle with Python Random(361001) and draw independent uniform angles in label order, query first and obverse first. Every side uses the minimum enclosing circle of the largest external grayscale contour below 229. Center the square there and use the integer part of the radius as its width. Apply bicubic rotation, area resize to 464 × 464, percentile normalization and circular masking as specified in the audit. The same rule applies to both sides. No candidate or window changed after freezing.

## Independent labels

[RRDP](https://numismatics.org/rrdp/) publishes Richard Schaefer's die attributions for [RRC 361/1c](https://numismatics.org/crro/id/rrc-361.1c). The exact publication table URL and SHA-256 appear in provenance.json. Compare the obverse and reverse columns separately. Non-query dies may repeat. Only one other object carries [obverse 205](https://numismatics.org/rrdp/id/rrc-361.1c.o.205) and only one carries [reverse 218](https://numismatics.org/rrdp/id/rrc-361.1.r.218) in this set. The catalogue supplies the labels independently of registration. Uniform guessing among ordered distinct pairs succeeds once in 2,550.

| Label | Accession | Obverse ID | Reverse ID |
| --- | --- | --- | --- |
| q | DNB RO-00801 | rrc-361.1c.o.205 | rrc-361.1.r.218 |
| c27 | ANS 2002.46.262 | rrc-361.1c.o.205 | rrc-361.1.r.236 |
| c04 | ANS 1981.165.2 | rrc-361.1c.o.202 | rrc-361.1.r.218 |
| c42 | DNB RO-00808 | rrc-361.1c.o.175 | rrc-361.1.r.177 |

## Registration and limitations

The #769 solver initially placed the true mates fourth and 24th on this frozen set. We developed the following shared scoring method with the labels known. These are in-sample results. They establish reproducibility for these exact crops, with no claim of generalization or of resolving the old window.

The initial search scans 360 degrees and six scales using bandpass intensity, edge strength and double-angle gradient components at 64 pixels. A finer search and patch-based RANSAC propose one similarity at 96 pixels. Subsequent coordinate searches refine that pose at 96 and 192 pixels using unsigned edge directions. Doubling angles lets opposite contrast polarities agree. The last pass subtracts a Gaussian-smoothed orientation field to isolate small contour changes. All comparisons use shared support. There is no local stretching or specimen-specific parameter.

The score divides the final detail cosine by the larger of 0.4 and the 96-pixel contour cosine. This discounts detail agreement expected from matching the general silhouette. The floor limits amplification for weak registrations. For example, c42 has a higher raw reverse detail cosine than c04 (0.11606 versus 0.10806), but much higher broad agreement (0.64067 versus 0.40218). The resulting scores favor c04. The normalization matters. Holding the poses fixed, both winners survive floors of 0.375, 0.40, 0.425, 0.45 and 0.50. At 0.35 the reverse winner changes to c16 and at 0.60 to c08.

| Side | First | Second | Margin | Restored c42 |
| --- | --- | --- | --- | --- |
| Obverse | c27 · 0.328106 | c13 · 0.262405 | 0.065701 | 45th · 0.133359 |
| Reverse | c04 · 0.268683 | c05 · 0.248681 | 0.020002 | 17th · 0.181161 |

[Full rankings](rankings.json) include all 51 scores per side at 0°, 90°, 180° and 270° counterclockwise query rotation. Poses give CCW degrees, scale, x and y translation in the 96-pixel frame. All four runs select c27 and c04.

## Image-only controls

| Method | Obverse | Reverse | True ranks | Reward |
| --- | --- | --- | --- | --- |
| SIFT + RANSAC | c07 | c08 | 2, 32 | 0 |
| ORB + RANSAC | c47 | c21 | 41, 4 | 0 |
| Polar rotation NCC | c38 | c42 | 20, 36 | 0 |
| Masked polar Sobel NCC | c05 | c49 | 9, 23 | 0 |
| Global intensity registration | c13 | c42 | 11, 44 | 0 |
| Blind agent (`gpt-6.3-astra xhigh`) | c27 | c38 | 1, — | 0 |

SIFT ties c07 and c27 at four obverse inliers. Feature ties use ascending ID. See [four controls](baseline_results.json), [intensity registration](registration_results.json) and [blind evaluation](frontier_test.json). In the single blind evaluation on this frozen 52-coin set (93 commands, 977.7 s), `gpt-6.3-astra (xhigh)` recovered obverse `c27` but selected `c38` over true reverse mate `c04` (`reward = 0`).

## Reproduction

From the task folder, run these commands sequentially. The optional argument to audit.py is a flat directory of original JPEGs. Include tab0.csv through tab8.csv to replay the full catalogue audit. The original images and tables are external to the task environment. The local build used OpenCV 4.10.0.

~~~sh
python authoring/audit.py
python authoring/rank.py
python authoring/cv_baselines_fail.py
python authoring/global_registration.py
python authoring/evidence.py
python tests/test_outputs.py
~~~
