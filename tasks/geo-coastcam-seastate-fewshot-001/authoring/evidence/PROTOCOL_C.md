# VARIANT C PROTOCOL — three well-supported unbuffered WMO grades (SMOOTH/SLIGHT/MODERATE), pre-registered

Status: **new exploratory diagnostic protocol, frozen before selecting/viewing any variant-C item or outcome. Public released contaminated CoastCam data only; no PR/package authorization from this protocol. No human-rating gate.**

Frozen 2026-12-26T23:11:00Z UTC (07:11 CST). T0 follow-up 22:51:47Z; original follow-up hard stop 23:51:47Z; expanded autonomous window authorised.

## 0. Why variant C after A and B (all attempts reported)
- Variant A (coarse buffered CALM=WMO1–2 ≤.35, SLIGHT .65–1.05, MODERATE_PLUS≥1.40) was workable but too easy: Claude Opus5.5 few-shot24/24 (zero-shot24/24 post-A1), GPT-6-Astra24/24; trained DeiT-III/others24/24. Design-level too easy, not evidence CoastCam/impossibility.
- Variant B (four WMO grades 1–4 unbuffered, three exemplars/grade) gave frontier binary failures (Claude Opus5.5 20/24 acc/macro .833, GPT-6-Astra17/24 acc/macro .708; both valid, errors adjacent only), but the trained ML baselines failed to predict WMO1/RIPPLED at all: 27 reachable bench seeds (9 architectures×3) had WMO1 recall 0; DeiT-III Small3-seed ensemble macro recall .667<.75. Thus B is **inconclusive/ill-posed** for proving a learnable hard task: rare WMO1 has virtually no supervised support and may not be visually recoverable.
- Variant C is a principled next design: **drop only WMO1 (the unsupported grade) and otherwise keep the three sufficiently supported natural WMO grades without merging or artificial buffers**. This tests the hypothesis that frontier difficulty lies at natural SMOOTH/SLIGHT/MODERATE boundaries while trained supervised models can learn them. C is not a retune of B outcomes/threshold; B reported in full. Henry explicitly authorised difficulty adjustment and forbids categorical task NO-GO.

## 1. Data/ground truth and classes
Unalakleet c1 public released CoastCam-SeaState v1, JARVIS `~/datasets/CoastCam-SeaState/{train,test}/images`; metadata `/tmp/hshen14_vle_coastcam/metadata_all.csv`. Eligibility: site unalakleet,camera c1, local_solar_hour in[9,15], brightness in[40,230], hs_m nonmissing, released `wmo_sea_state`∈{2,3,4}. Train exemplars only; test queries only (released week-block split; val unused). Public released data contaminated/diagnostic only.

| Token | WMO code/desc | Hs partition (released dataset mapping) |
|---|---|---|
| `SMOOTH` | WMO2 / smooth (wavelets) | 0.10 < Hs ≤ 0.50 m |
| `SLIGHT` | WMO3 / slight | 0.50 < Hs ≤ 1.25 m |
| `MODERATE` | WMO4 / moderate | 1.25 < Hs ≤ 2.50 m |
No buffers/no merged classes within C: all test WMO2/3/4 frames eligible regardless of proximity to boundaries. WMO1 and WMO5–6 excluded upfront (WMO1 unsupported; 5–6 absent at Unalakleet c1). Class frequencies naturally imbalanced in data; query set intentionally balanced for evaluation. Limitations: single camera/public; boundary labels subject to buoy distance ±time proxy; need fresh unseen later.

## 2. Deterministic selection
Seed **`20261227C`**. Key=sha256(f"{SEED}|{image_path}") ascending; image_path = released `image` string.
- Queries test only, **8 per class=24**: SMOOTH/SLIGHT: walk key order, accept at most 1 per UTC date (`date_utc`) until8 (plenty distinct dates). MODERATE: key order, at most2 per UTC date until8 (available22 over4 dates). If fewer any class, use all and record.
- Privacy/quality inspection before any reader: contact sheet of selected queries+exemplars; if obvious people/plates, replace offending query with next key-ordered eligible same-class frame respecting caps, or exemplar next candidate; rederive presentation IDs; record in `AMENDMENTS_C.md` before readers. No outcome-based replacement. Do not reject frames for color cast/fog/wave ambiguity; log them.
- Exemplars train only, **3 per class=9**: key order sha256(f"exC|{SEED}|{image_path}"), distinct `week_block` within class, each exemplar date ≥14 days from every selected query UTC date. If class cannot supply3, fallback tiers: ≥7 days; ≥3 days; then distinct weeks only. Record.
- Final query presentation order: sha256(f"orderC|{SEED}|{image_path}") ascending -> Q01..Q24. Exemplars grouped class order IDs E1..E9 (E1–3 SMOOTH, E4–6 SLIGHT, E7–9 MODERATE). Keep key/provenance outside blind bundle.

## 3. Preprocessing and prompt (samples + explanation only)
Identical deterministic crop top32+bottom40 for2048×1536 (proportional otherwise), resize1024 wide LANCZOS, JPEG88, EXIF stripped, neutral IDs. Bundle ≤30MiB diagnostic (do not package).
Prompt (frozen; must be copied verbatim to bundle):
```
You will classify the sea state shown in coastal camera photos. All photos come from the same fixed shore camera. The sea-state grade is determined from significant wave height (Hs) measured by a nearby wave buoy:

- SMOOTH: Hs above 0.10 and at or below 0.50 m. Smooth (wavelets): small wavelets, no breaking crests or whitecaps.
- SLIGHT: Hs above 0.50 and at or below 1.25 m. Slight: short waves, perhaps some scattered whitecaps or small breakers.
- MODERATE: Hs above 1.25 and at or below 2.50 m. Moderate: larger waves, more whitecaps and breaking waves or foam.

These descriptions are illustrative, not strict pixel rules.

Labelled examples (3 per type):
[E1–E3 images] SMOOTH
[E4–E6 images] SLIGHT
[E7–E9 images] MODERATE

Now classify each query photo Q01–Q24. The types may occur in any proportion.
Answer with ONLY one JSON object in exactly this form, using one literal label for every query:
{"answers": {"Q01": "SMOOTH", "Q02": "SLIGHT", "Q03": "MODERATE", ... continue for all Q01 to Q24}}
Do not use pipes, ellipses, Markdown fences, or explanations.
```
Only class definitions+terse visual sentence+3 exemplars/class+queries+schema; no pixel rules/thought recipe/counts/time/site/filename/Hs for queries. Same camera stated true. Reader mappings explicit.

## 4. Schema/scorer
Output one JSON `{"answers":{"Q01":"<TOKEN>",...}}`; nested-object-safe extraction; valid tokens exactly SMOOTH,SLIGHT,MODERATE after strip/upper; no synonym repair; missing/invalid=wrong; invalid JSON all wrong. Ordinal SMOOTH=0,SLIGHT=1,MODERATE=2. Metrics accuracy, per-class recall (8 each), macro recall, confusion, ordinal MAE, count ≥2-step errors.
**Binary VLE-style reward=1 iff** all24 valid labels AND every class recall≥6/8 AND zero errors spanning2 ordinal grades; else0. Uniform-random chance accuracy1/3; random binary pass probability to report (Monte Carlo). Constant baseline scores1/3 fails. n=24 pilot, wide uncertainty.

## 5. Readers/baselines
- Claude Opus5.5 via fresh read-only `siai-cc` in sanitized cwd (Read only), explicit image paths; GPT-6-Astra via Codex CLI `--image=` ordered attachments on isolated copy. Exact frozen prompt text; both automated evidence not ground truth. Record outputs, model ids, timestamps, tool/attachment audits. If binary fail/ambiguous, optional repeat runs to test robustness, report all.
- Primary trained baseline T: same reachable DeiT-III Small seeds0–2 (`~/seastate_weights/_coastcam_runs_20261114/bench/deit3_small_s{0,1,2}/probs_test_wmo.npy`, test4030 rows released order), average softmax then **argmax over allowed WMO codes2,3,4 only** (excluded class1 ignored; no prediction outside target labels); map2→SMOOTH,3→SLIGHT,4→MODERATE. Report individual seeds, ensemble, Base seeds0–2/ensemble descriptive; optionally other reachable architectures descriptive. No refit on queries. T is heavily supervised public-train upper-bound-ish reference (saw exemplars+~18k multi-site train, uncropped), not information-matched.
- Optional budget-matched k-shot frozen ImageNet nearest-centroid on same9 exemplars; only if time.
- **Candidate hard signal before outcomes**: both tested frontier models fail binary under C (and if repeated, fail consistently), while primary trained T macro recall≥0.75 (binary pass preferred; if T .75-.99 and not pass note); no evidence labels misaligned. Then candidate for further validation/fresh replication, not automatically PR-ready.
- **Too easy**: either frontier passes binary with macro recall high (≥.75) → C fails difficulty.
- **Inconclusive/ill-posed**: both fail but T macro<.75 or T also fails badly; failures due obvious non-wave cues/ambiguous labels.
- No human/captain gate. No PR/Docker/upload/external contact from this protocol. Report all variants A/B/C honestly; no categorical NO-GO on CoastCam idea. Fresh prospective frames/frozen truth and independent replication remain necessary for final VLE submission regardless.

Frozen hash/timestamp in `PROTOCOL_C.sha256` and progress before selection.
