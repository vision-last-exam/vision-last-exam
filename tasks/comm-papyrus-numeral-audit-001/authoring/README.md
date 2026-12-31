# Deir el-Medina catalogue · local v3

The physical source is the two Museo Egizio photographs and the DDD readings listed in NOTICE. The recording stations, shuffle and periodic loss are simulated. They do not describe ancient bookkeeping or an actual museum data loss. This is a controlled comparison using the v2 station lists and timeline, with positions 4, 8, …, 156 hidden. The mask depends only on position. All 190 original records are retained. No box was selected or dropped because a model disagreed. The visible part of the log contains 118 records.

## Reproduction

Run with Python 3.11 and -B from the task directory. No network or model is needed for the following checks.

- `python3 -B authoring/recover.py` computes all supports from the prompt and reference readings. Pass a path to a JSON reading list instead to test a proposed transcription. A null result means no complete history.
- `python3 -B authoring/verify.py` regenerates the loss pattern and independently counts distinct complete fillings, working from the end. It checks every support count against the forward and backward calculation. No station identity is graded.
- `python3 -B authoring/initial_fit.py authoring/v1-diagnostic.json` measures the minimum changes required for the old unassisted reading list. That diagnostic predates v2 and v3 and saw neither log. The fit is calculated before comparing to the source.
- `python3 -B authoring/sensitivity.py` checks all unequal-value exchanges and all single changes to the other 32 key classes.
- `python3 -B authoring/check_grader.py` checks set order, malformed data, missing values and spurious alternatives.

For the source join use samples.json, DDD_annotations.zip and the two original full_papyri JPEGs with prefixes 095 and 096 in one directory. From there run the absolute path of authoring/verify.py with --sources, Pillow and NumPy. The original extraction in accounts.py joins digit-labelled preservation-code 1 records to polygon bounds by document, upper-left coordinates and class. It shuffles with seed 274 and takes one example of each value. The reference photographs were converted to grayscale and encoded as JPEG quality 96. The seed file reconstructs the station order for auditing. It is absent from the solver environment.

## Controls

V1 tested 33 balance differences (19/33). An additional diagnostic had 146/157 readings correct. V2 supplied the entire merged stream and yielded 157/157. V2 is a positive control with more information. It is not a blind solve of the damaged log. Here the old diagnostic can be made log-compatible with six substitutions. Its reference error count is eleven. The shortest edit alone cannot fix the readings at Q15, Q20, Q23, Q64, Q78 and Q130.

Changing one query to one of the other 32 classes yields 5,024 perturbations. 3,471 make the log impossible and 1,553 change the answer while preserving feasibility. In 5,552 cross-panel swaps of different readings, 4,838 violate the surviving log, 597 change the answer and 117 preserve it. The log supplies a global constraint and leaves consequential visual choices. A single sign can affect several sets. Report both the individual readings and the sets. Counts of wrong sets are not counts of independent visual mistakes.

Codex assisted with design and verification. There is no measured human performance threshold.

## Which sites actually require a reading?

Run `python3 -B authoring/support.py` to obtain the image locations supporting each missing value and the numbers of full paths on which they occur. Sixteen gaps admit records from either panel. For each query, sum its path counts across gaps. Exactly 31 queries have the full 663,552 paths in this sum. Those queries always occupy a gap under the reference readings. For example Q15 supplies record 80 in every history. Misreading it as 5 instead of 50 still permits a complete merge, but changes the supports at records 76 and 80. The 31 queries are an audit result, not extra information in the problem.

## Frozen v3 blind evidence

One GPT-6.3 Astra xhigh run in a fresh Docker workspace with no external network, no web search, only the prompt, the two read-only images, and terminal and PNG viewing. The solver could run code. The runner operated outside Harbor. Neither the verifier, original metadata, earlier answers nor the full v2 log were mounted. The agent completed normally. See [trial](xhigh-v3/run.json), [tested files](xhigh-v3/tested-files.json), [readings](xhigh-v3/readings.json) and [answer](xhigh-v3/answer.json).

The model got 154/157 source readings and 34/39 gap sets correct, including 23/25 singleton and 11/14 multi-valued sets. Reward was zero. The surviving log permits 1,216,512 histories under the model's readings. All 39 submitted sets reproduce exactly with those readings. Thus the aggregate failure traces to three disagreements with the DDD transcription. Two involve the same recurring form. Treating five wrong sets as five independent errors would overstate the result.

| Query | Panel | DDD | Model |
|---|---:|---:|---:|
| 20 | 1 | 900 | 300 |
| 65 | 2 | 300 | 600 |
| 130 | 2 | 900 | 300 |

| Gap (log position) | Reference | Model |
|---|---|---|
| 2 (8) | 50, 100 | 50, 100, 600 |
| 4 (16) | 900 | 100, 500, 600 |
| 5 (20) | 500 | 100, 500 |
| 10 (40) | 3, 900 | 3, 300 |
| 11 (44) | 3, 900 | 3, 300 |

Run `python3 -B authoring/replay_trial.py`. Of the eight subsets of corrections to these three readings, only correcting all three recovers all the target sets. Correcting Q20 alone leaves no complete history. Correcting Q20 and Q65 together leaves just gaps 10 and 11 wrong. Q130 resolves these. The script uses null when no complete merge exists.

For a limited visual counterfactual, hold the other 154 readings fixed and try 300, 600 or 900 at each of the three sites. Fifteen of 27 triples satisfy the surviving log. Only the DDD triple produces all the reference sets. The surviving log alone cannot select it. At Q20 and Q130 compare the oblique cap above the short strokes on the right and the closely repeated context across the two photographs. Q65 has a more upright group like Q45. In the example of 600 the long stroke turns up before the last separate mark. These comparisons help locate the salient ink. They do not establish a universal rule for hieratic numerals. The reference values come from the original DDD records. The historical v2 trial identified all three correctly with the complete stream, which gave the solver additional evidence.

A verifier should distinguish exact reconstruction conditional on that transcription from a demonstration of human difficulty. No trained-reader timing experiment was conducted. This is a single failure on a new version and does not establish a stable failure rate. The archived v1 trial used the prompt ending at the image credit, prior to the extra JSON format paragraph.

## Review links

- [Version history and replay](history/README.md) · [157 readings](evidence/readings.csv) · [39 gap sets](evidence/gaps.csv)
- [Independent source check](evidence/independent.json) · [Complete paths by value](evidence/analysis.json) · [Source queries for each gap](evidence/support.json) · [Corrections](evidence/corrections.json) · [Sensitivity](evidence/sense.json)
- [Visual comparison of Q20, Q65 and Q130](evidence/polys.jpg). The orange outlines show DDD polygon annotations. The review sheet uses enlarged or reduced crops with contrast adjustment, available only as authoring evidence. The solver sees the original grayscale scans and rectangular coordinates.

The comparison sheet derives from the same photographs and annotations credited in [NOTICE](../NOTICE), CC BY-NC-SA 4.0. The original V1 diagnostic and V3 trials were performed with different instructions. Neither set of results substitutes for the other.
