# Results — calibration and final evidence

Final formulation: **F**, 33 USGS CoastCam Unalakleet c1 frames, compact numeric Hs definitions plus terse visual guides, exact all-24 scoring. Ground truth is the objective nearby-buoy WMO grade. All earlier design attempts and outcomes are preserved below.

## Design progression

| Variant | Formulation | Outcome | Decision |
|---|---|---|---|
| A | Coarse buffered classes, relaxed threshold | Claude Opus5.5 and GPT6-Astra24/24; trained24/24 | too easy |
| B | Four unbuffered WMO1–4 classes | Claude5.5 20/24, GPT6-Astra17/24 binary0; all27 trained seeds WMO1 recall0 | WMO1 unsupported; not used |
| C | Three unbuffered WMO2–4 grades, relaxed threshold | Frozen diagnostic prompt: Claude5.5 and GPT6-Astra both binary0. Trained ensemble21/24 passed old threshold. Verbose final C instruction: Claude passed1/2 (21/24) failed1/2; GPT failed | superseded by exact rule |
| D | No-numeric-Hs qualitative hints (ablation only) | Claude5.5 0/4 old-threshold passes, accuracy.75–.792; GPT6-Astra2/4 passes | weaker specification; not adopted |
| E | Compact numeric Hs, old relaxed threshold | Claude5.5 3/4 passes; GPT6-Astra3/4 passes, accuracy.833–.75 | too easy under relaxed threshold |
| **F (final)** | **Compact numeric Hs + exact all-24 + strict keys** | **both flagship models fail3/3 runs**; all old models fail exact too | submission task |

The final F formulation follows the updated VLE rule requiring exact all-items match for discrete multi-item classification. It uses the same C post-A1 assets, labels and preprocessing; no item was reselected on frontier outcomes. A–E raw outputs remain in earlier outboxes; normalized D/E metrics are in `evidence/variant_D_E_metrics.json`.

## Final F flagship results

Both models received only the sanitized bundle: `instruction.md`,33 assets, no tests/answer key/authoring, no web/search tool.

| Flagship model / effort | Runs | Correct per run | Binary reward | Wrong items |
|---|---:|---|---:|---|
| **Claude Opus5.6 xhigh** (`claude-opus-5-6`, firstParty) | 3 | **20/24 each** | **0 each** | Q05,Q10 SMOOTH→SLIGHT; Q18,Q23 SLIGHT→SMOOTH (identical all runs) |
| **GPT-6.3 Astra xhigh** (`gpt-6.3-astra`) | 3 | **18/24,20/24,18/24** | **0 each** | Q05,Q10,Q18,Q23 all runs; plus Q01/Q12 in runs1,3 |

All six outputs are valid exact-key JSON with valid uppercase labels. Errors are adjacent-grade visual boundary cases near Hs0.50–0.56m. No format, timeout, tool, or web failure. Opus transcripts: only `Read` calls on 34 bundle paths, webSearchRequests0. GPT transcripts:33 attached images each, no tool calls. Model/CLI details and raw logs: `FLAGSHIP_FAILURE_F.md`, `evidence/flagship_F/`.

## Trained baseline and chance

- Existing 27-seed/9-architecture benchmark: best seed DeiT-III Small s0 **23/24 (.958)**; primary3-seed ensemble **21/24 (.875)**; seeds range .75–.958; none passes exact24. This confirms the visible signal while exact24 exceeds these models.
- Random uniform labels20k draws: mean accuracy.334, exact-24 pass0; theoretical exact24 probability3^-24≈3.54×10^-12. Constant label0. Text-only flagship GPT6.3 no-image run raw invalid JSON→reward0; tolerant extraction10/24, exact0.
- Earlier detailed C baselines and metrics are in `evidence/baselines_c.json`, `metrics_variant_c.json`.

## Verifier and official checks

- `tests/evaluate.py` is offline stdlib: strict duplicate-key detection, rejects NaN/Inf, requires top-level `{"answers":…}`, exact keys Q01–Q24, exact uppercase labels, reward1 iff all24 match. Invalid input exits0/reward0.
- `authoring/code/test_evaluate.py`: **23/23 passed**. Evidence: `evidence/verifier_unit_tests_F.txt`.
- Validator: PASSED0 warnings on current main81a663 (final validation log in `evidence/`). Harbor0.31.0 Docker on F: oracle1.000/nop0.000; logs `evidence/harbor_F/`. Final metadata/authoring edits preserve runtime files.
- Privacy: `PRIVACY_AUDIT_F.md` — YOLO11x and YuNet full-res/tile screening; all candidate hits manually adjudicated as non-human; no faces/people/plates in final33.
- Data status: released public USGS CoastCam via CoastCam-SeaState v1; USGS public domain/CC0-1.0. All frames are public, not fresh prospective captures; airgapped evaluation, stripped metadata and neutral names. License evidence `evidence/USGS_RSCC_LICENSE_FAQ.md`.
