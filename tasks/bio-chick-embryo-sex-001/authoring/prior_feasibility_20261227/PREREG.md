# PREREG — Sexing → VLE feasibility (frozen 2026-12-27 ~07:30 EST, before any 2026-12-27 use of sex labels on images)

Author: Claude Opus 5.5 worker on siai-0. Data: Mahler et al., Zenodo 10.5281/zenodo.20316359 v1 (CC-BY-4.0), released files only.
Prior label-using analyses of these data exist (12-14 run: S1/S5 CNN AUC 0.575–0.658). This PREREG covers only the *new*
2026-12-27 analyses. The labels' sha256 / md5 are in `provenance/labels/` (md5 HH19 main d022d943…, HH25 main 8a15cf4b…).

## 0. Image selection and preprocessing (label-blind, fixed)
- One image per (egg, stage): highest Grade, then main folder before `Lower_quality/`, then lowest Real_ID.
  (`code/fetch_cache.py`; sex is never used for selection.)
- Heart crop as in Mahler et al. / 12-14 S1: centred 3000×3000 square; 30×30 box filter; argmax in the central 60 %;
  2300×2300 crop around it (clamped) → 512×512 bilinear (uint16 cache). Task-asset form: per-image 0.5/99.5 percentile
  → 8-bit, bilinear resize to 256×256, PNG.
- Primary stage panel: **HH19** (1,141 eggs; 543 F / 598 M). HH25 reported secondary only if fetched in time.

## 1. Variant V1 — VLE-standard few-shot sex classification (k exemplars/class + n queries)
Decision is **analytic, fixed now**: the best per-egg accuracy ever observed on these data is 62.1 % (12-14 ensemble,
both stages, ~1,000 training eggs, GPU). With n ≤ 24 queries and a pass threshold giving random-guess pass < 1 %,
a solver at 62 % passes ≤ 6 % (`analysis/power_designs.json`). V1 = **NO-GO** whatever the blind probe shows,
unless a blind model scores ≥ 14/16 (that would indicate a leak/shortcut to be investigated, not a valid task).

### 1b. Blind frontier probe of V1 (documentary)
- Pool: HH19 eggs whose cache exists at freeze time (154 files, eggs up to ~#289 — a disclosed restriction caused by
  download order), Grade 5 only.
- Exemplars: 4 F + 4 M; queries: 8 F + 8 M. Chosen per sex by ascending sha256("vle-sex-probe-" + egg_id);
  first 4 = exemplars, next 8 = queries. Query order: ascending sha256("vle-sex-probe-order-" + egg_id).
- Images: heart crop, 8-bit, 512×512 PNG, neutral names `E1..E8` (label stated in prompt), `Q01..Q16`. No IDs, no metadata.
- Prompt: states that these are LSCI blood-flow images of 3-day chick embryos in intact eggs, that sex was confirmed by
  PCR, that 8 of the 16 queries are female and 8 male, and asks for `{"answers":{"Q01":"female|male",…}}`.
- Solvers: Claude (`claude -p`, default model, Read tool only, isolated temp dir) and Codex (`codex exec` with `-i`
  images, read-only sandbox). One run each; a second run each if time allows. Every run logged in `blind/`.
- Score: per-item correct /16; binomial p vs 0.5. VLE-style reward = 1 iff ≥ 14/16 (random pass 0.21 %).
  "Promising" = ≥ 14/16 by any model (then: leakage audit). Expected outcome: ≈ 8/16.

## 2. Variant V2 — in-task supervised decoding ("information-existence check", like moon r4)
Task shape being tested: the sandbox contains N_train labelled heart-crop PNGs (one per egg) + 300 unlabelled query eggs
(exactly 150 F / 150 M, stated). Reward = 1 iff ≥ 171/300 correct (random pass 0.89 %, `analysis/power_designs.json`).
- Query draws: 5 draws s = 0..4. For each sex, sort HH19 eggs by sha256(f"vle-sex-q{s}-{egg_id}"), take first 150 →
  queries; all other HH19 eggs (841) → training set.
- Reference solver R (fixed): ResNet18 ImageNet-init, gray→3ch, 256 px input, augment = any-angle rotation, h/v flips,
  random resized crop scale 0.8–1.0, gamma 0.7–1.4; AdamW lr 3e-4, wd 1e-4, batch 32, 30 epochs, cosine; no early
  stopping; ensemble of 3 seeds (mean prob). Prediction: 150 highest-scoring queries = female.
  (Run on GPU for speed; one seed is re-timed on 8 CPU threads to check the 2 h / ≤ 8 CPU VLE budget — reported only.)
- Shortcut audit on the same draws (must all fail): (a) logistic regression on image statistics of the 16-bit crop and the
  full frame (mean, sd, p1/p5/p50/p95/p99, fraction > p99 of full, heart (y,x), crop clamped flag); (b) same on the 8-bit
  task PNG (mean, sd, entropy, PNG byte size); (c) metadata available to the author but NOT exposed (Egg ID, Grade,
  Real_ID, lowQ) — reported to quantify batch association only. Each: top-150 rule on the queries.
- **Decision:** V2 information-existence **PASS** iff R ≥ 171/300 on ≥ 4 of 5 draws **and** shortcuts (a),(b) < 171 on
  all 5 draws. Otherwise **FAIL → V2 NO-GO**. A PASS only makes V2 "conditionally feasible": it would still need VLE-fit
  review (it is an ML-in-sandbox task, the signal cannot be proven free of unrecorded acquisition confounds, labels are
  public on Zenodo), and I would build a local, clearly-labelled not-for-submission prototype.
- Secondary (reported, not decision): mean query accuracy and AUC per draw; Q200 variant (k = 117/200) using the first
  100 per sex of the same orderings with the remaining 941 for training.

## 3. Conventional-ML baseline (from 12-14, verified in pc_copy/REPORT.md, OVERNIGHT_REPORT.md)
ResNet18 MIL both stages AUC 0.602 [0.569, 0.633], acc 58.1 % (majority 52.1 %); per stage HH19 0.575 / HH25 0.592;
GoogLeNet two-view ensemble HH19 0.649 (60.2 ± 3.1 %), HH25 0.630, per-egg best 0.658 (62.1 ± 2.2 %);
hand features ≤ 0.541, metadata 0.512, label-free directions 0.498–0.518.

## 4. Amendments
Any change after freeze is appended below with time and reason; results already seen will be stated.

### Amendment 1 — 2026-12-27 ~07:45 EST (before ANY V2 result exists; V2 has not been run on real data)
Reason: lead/Henry correction (`_LEAD_CORRECTION_1228UTC.md`) asks to score LLMs against our own trained model, and the
current VLE `docs/TASK_DESIGN.md` (§3.1 ideal observer, §4.2 random < 5 %, §4.3 exact all-items match) makes the
threshold-accuracy V2 rule (≥171/300) non-compliant on its face. Already seen at this time: only the V1 blind results
(all chance). Additions (the original §2 decision rule is kept unchanged and still reported):
- A1.1 `v2_feas.py` additionally saves per-query ensemble scores (no change to training).
- A1.2 **Cohort-pair design V3** (all-items exact, compliant with §4.3): 5 pairs; each pair = one cohort of m female
  and one of m male query eggs (disjoint); the answer per pair = which cohort is female; reward 1 iff all 5 correct
  (random 1/32 = 3.1 % < 5 %). Solver rule = higher mean score. From each V2 draw's 300 query scores, estimate
  P(all 5 correct) by 20,000 random disjoint cohort assignments (seed 0), for m = 15 and m = 30 (5 pairs × 2 × 30 =
  300 eggs). **V3 information-existence PASS iff P(all 5) ≥ 0.90 at m = 30 on ≥ 4 of 5 draws** and the shortcut
  scores (a),(b) give P(all 5) < 0.20 on all draws.
- A1.3 **Same-item comparison**: train reference R (same recipe, 3 seeds) on all HH19 eggs except the 24 blind-kit eggs,
  score the 16 blind queries; report its correct /16 next to every blind LLM run (16 items cannot separate 62 % from
  50 % — reported descriptively only).
- A1.4 GPT gate: attempt `codex exec -m gpt-6.3-astra -c model_reasoning_effort="xhigh"` on the same kit once; if the
  model name is unavailable, log the error and report the gpt-6-astra runs as the closest available.

### Amendment 2 — 2026-12-27 ~08:20 EST: exploratory alternative (NOT sexing), declared before running
Already seen: all V1/V2/V3 results (sexing NO-GO). Question: is **same-egg cross-stage matching** (12 HH19 images ↔ 12
shuffled HH25 images of the same 12 eggs, exact bijection, random pass 1/12! ≈ 2e-9) information-bearing but not
trivially solved? Label-free baselines only (sex labels unused), Hungarian assignment on similarity:
 M-b global intensity histogram/percentile stats of the full frame; M-c frozen ImageNet ResNet18 embeddings
 (full frame and heart crop, cosine); M-d M-c after rotation-invariant pooling (mean over 4 rot90 × flip).
Set types: (i) 200 random sets of 12 from the 809 paired eggs (seed 0); (ii) 60 "same-batch" sets = 12 consecutive
egg IDs among paired eggs (harder: same acquisition session). Report exact-bijection rate and per-item accuracy.
Reading (descriptive, not a GO): any baseline ≥ 90 % exact on (ii) → too easy for VLE (§2.1.5 classical CV);
all baselines ≤ 1/12 per item on (ii) → no evidence of recoverability; otherwise "plausible, needs its own round".
