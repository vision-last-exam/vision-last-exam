# Local variant B, v0.2.0

Relative to the original submission 97ef4817, omit the supplied formula and divination subtype. Replace the complete exemplar E with 续 3.21.1 (vol. 3, PDF p.43), clockwise 270 degrees. This is the existing BC1 crop from the separate K12 development materials. See NOTICE and plates.json. All other PNGs, answer and evaluator remain unchanged. The submitted v0.1.0 trials do not evaluate this variant.

The reference follows 浮流, 繭山龍泉堂藏甲骨初步校理, [item 10](https://www.fdgwz.org.cn/Web/Show/11039), which places HeBu 12656 under Heji 36930. See compare.html for the two competing placements. Expert attribution is separate from whether a reader can infer that placement from these nine images. The article and the original E are not solver inputs.

## Evidence available in the images

First rotate F by 270° clockwise and compare its two possible continuation columns. X ends with a vessel-shaped graph at approximately (100,143). On the right the upper graph around (282,101) resembles that same form closely, followed by a 王-like graph. A stroke-similarity fit may therefore select the right side. As a continuation it duplicates the graph immediately above the break. The left side has a worn upper form near (100,97) and a curl near (106,168), consistent with 王 and 旬 after 貞. The latter order fits the conventional sequence in this class of inscriptions. Recognizing the signs and the convention requires domain knowledge. These identifications are a retrospective reading informed by the publication. The prompt no longer names the formula or this subtype.

In the supplied images alone, nine comparisons centered on the two competing columns give a stronger repeat on the right. Similarity does not establish continuity. Forcing only a fit to the outer profiles leaves overlapping residuals. Comparing selected windows therefore explains the tension between the placements, without establishing a fully automatic way to identify the piece and pose. A search with the X glyph across all eight pieces actually ranks a pose of B first for each of three window sizes. The geometry and the interpreted text should be evaluated separately.

The new E is Heji 36696, listed in item 5 of the same study. The text there concerns journeys. Item 7 shows that C (HeBu 12818) also has a related sequence in the source transcription. This does not guarantee an intact, legible example on the cropped historical print. None of C's best-scoring grid patches at either size gives the answer. One of 85 patches happens to return it. This exploratory screen cannot exclude a more effective template or a different solution.

## Reproduce the checks

Python 3.11 with NumPy 2.4.3 and OpenCV 4.13.0. From this directory run the scripts below. Their stdout is recorded in diagnostics. The plate registration is a separate external-reference check. Do not supply the article or the evidence to the solver.

```sh
python3 -B diagnostics/verify.py
python3 -B diagnostics/image_only.py
python3 -B diagnostics/alternatives.py
python3 -B diagnostics/repeat.py
python3 -B diagnostics/c_source.py
python3 -B diagnostics/plate_check.py /path/to/20230731215401221086.jpg
```

* verified.json covers 96 possible legal answers, 51 invalid files or outputs and exact three-field scoring.
* baselines.json contains automatic matching and contour tests. The former uses three interior patch sizes, X or pooled A–H sources, max or mean, full height or a 65–155 px band and two separate scale grids (0.7–1.3 and 0.5–1.5). No manually selected sign is supplied. All 48 settings miss. The profile test varies threshold, center span, scale and detrending. All 90 settings miss. Counts are settings on one known instance. They are not independent trials.
* compare.json contains the within-F sign comparisons and a separate threshold sweep of X center measurements. For five thresholds, allow ±10 pixels around two hypothesized shifts (3 and 183 px). Each placement stays in its own third. repeat.json contains the unconstrained pose comparison. These are diagnostics on interpretation, not score criteria.
* c-source.json tests disjoint 48 and 72 px grids on upright C. Patches require 80% foreground. Exclude C itself and keep other orientations free. This source was chosen after checking the published text. No claim is made about all possible windows.
* registered.json uses a [published rubbing composite](https://www.fdgwz.org.cn/Content/ewebeditor/uploadfile/2023/07/20230731215401221086.jpg), SHA-256 verified inside the script. AKAZE and SIFT register all nine inputs, with at least 130 distinct inlier positions for F versus at most 5 for any other lower candidate. Five threshold measurements for each method put the X center between 22.11% and 22.37% of the lower span from the left. Both methods agree on the nearest quarter turn. This corroborates the label only. The composite is not part of the task.
* sources.log records verification of both volume hashes, the JPEG crop hashes and inverse-rotated grayscale arrays against all nine source crops. Source page coordinates are in plates.json. The host public-domain marks and limitations are described in NOTICE.
