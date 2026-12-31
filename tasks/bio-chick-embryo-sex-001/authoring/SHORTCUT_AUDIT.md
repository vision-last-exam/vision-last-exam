# Shortcut and leakage audit (released-data sexing task)

Source of numbers: worker outbox 2026-12-27, `analysis/v2/` + `analysis/v3_cohort.json`; re-checked with our
both-day reference scores where noted. Same frozen query eggs and 20,000-simulation V3 cohort rule (m=30).

## Features tested (never exposed in the task)
- `shortcut_a_rawstats`: raw 16-bit heart crop & full-frame statistics (mean, sd, percentiles, saturated fraction,
  heart position, crop-clamp flag) — logistic regression→ top-150 rule in V2 / cohort mean in V3.
- `shortcut_b_png8stats`: only 8-bit task-PNG statistics/entropy/size.
- `meta_not_exposed`: original Egg ID, Grade, Real_ID, lowQ flag (deliberately not exposed in task assets).

## Single-egg results (V2; pass needs ≥171/300 correct)
Per draw 0–4, V2 reference ResNet18 correct [168,160,174,146,170] → 1/5; its AUC [.565,.537,.630,.526,.587].
Shortcut top-150 correct counts:
- rawstats: [164,148,148,144,134]; AUC [.501,.497,.462,.475,.469]
- png8stats: [156,142,154,146,162]; AUC [.514,.468,.510,.481,.520]
- metadata: [152,128,136,140,152]; AUC [.480,.406,.442,.474,.496]
None reaches 171; none is consistently above chance. The same frozen query draws were used for our both-day
GoogLeNet reference (V2 pass 3/5; V3 pass below).

## V3 cohort simulations (P(all 5 correct), m=30; R=20,000, rng seed0)
| draw | shortcut_a | shortcut_b | metadata |
|---|---|---|---|
| 0 | 0.0 | 0.001 | 0.0 |
| 1 | 0.0 | 0.0 | 0.0 |
| 2 | 0.0 | 0.0 | 0.0 |
| 3 | 0.0 | 0.0 | 0.0 |
| 4 | 0.0 | 0.0015 | 0.0 |

All shortcut P(all5) ≤ .0015 (rule: <.20). Raw/8-bit hand statistics and non-exposed metadata therefore fail
the cohort pilot; there is no evidence the reference's 4/5 draws success is a metadata/shortcut artefact.
The worker's V2/V3 shortcut pipeline is in `outbox_1227/code/v2_feas.py`, `v3_cohort.py` and stored score arrays.
Other assessed leak vectors: original egg number (AUC ~0.50–0.53), file times/sizes (zip packaging time), number
of images per egg (AUC ~.51), stage/grade/lowQ (~.49–.51), original file names/headers (PNG no text metadata;
JPEG re-encoded). Images in our task contain no embedded metadata.

## No-label / blind baselines
- All-`A` answers to the five pairs: 4/5 → reward 0 (pair_1 is B). All-`B`: 1/5 → reward 0.
- Random guess: 1/32 = 3.125% pass chance.
- Few-shot frontier LLM probe (single-egg, same release): Opus 5.6 xhigh 6/16, GPT-6.3 Astra xhigh 6/16 (reward 0),
  Opus 5.5 6/6, gpt-6-astra 6/8; reference CNN 10/16. See FRONTIER_BLINDS.md.
