# Flagship-model failure evidence — final formulation F

Final task: `geo-coastcam-seastate-fewshot-001`, compact numeric-Hs instruction,33 images, exact all-24 reward, strict keys. Upstream main `81a66303fcff3117163111497158fa69c49dcbb6` retains the §2.2 flagship gate and §4.3 exact-all-items rule and adds a required Ground Truth Provenance bullet. This evidence was produced on the same task files now submitted.

## Result: both flagship models fail every run

| Flagship model (effort) | Run | Correct | Accuracy | Binary reward | Adjacent-grade errors |
|---|---:|---:|---:|---:|---|
| **Claude Opus5.6 xhigh** (`claude-opus-5-6`, firstParty) | 1 | 20/24 | .833 | **0** | Q05,Q10 SMOOTH→SLIGHT; Q18,Q23 SLIGHT→SMOOTH |
| same | 2 | 20/24 | .833 | **0** | same four |
| same | 3 | 20/24 | .833 | **0** | same four |
| **GPT-6.3 Astra xhigh** (`gpt-6.3-astra`) | 1 | 18/24 | .750 | **0** | Q01 MODERATE→SLIGHT; Q05,Q10 SMOOTH→SLIGHT; Q12 SLIGHT→MODERATE; Q18,Q23 SLIGHT→SMOOTH |
| same | 2 | 20/24 | .833 | **0** | Q05,Q10,Q18,Q23 |
| same | 3 | 18/24 | .750 | **0** | same six as run1 |

Every response is one valid JSON object with exactly top-level `{"answers":…}`, exactly Q01–Q24, and exact uppercase labels. No missing/extra/duplicate key, parse error, timeout or container failure occurred. Exact all-24 reward is0 in all six runs.

### Attribution
- Errors are **adjacent WMO grades** only: SMOOTH↔SLIGHT or SLIGHT↔MODERATE. No two-grade/opposite errors.
- Repeated boundary items: Q05 and Q10 (true SMOOTH, Hs0.47/0.45m, near WMO2/WMO3 0.50m boundary) were predicted SLIGHT by both models in every run; Q18/Q23 (true SLIGHT, Hs0.52/0.56m) were predicted SMOOTH in all six runs. Q01 (MODERATE Hs1.26m) was missed by GPT in2/3; Q12 SLIGHT→MODERATE appeared in GPT runs1/3.
- Both models classify18–20/24 and handle all classes/formats correctly. Their remaining errors concentrate consistently on fine adjacent sea-state boundaries. This is visual/reasoning difficulty, not formatting or prompt ambiguity.
- No metadata shortcut: all queries are same-camera cropped stills with neutral names, no timestamps/EXIF/Hs; exemplars and numeric definitions are identical for both models. The audio/network paths are absent and no web search was available.
- Earlier non-flagship model runs (Claude5.5/GPT6-Astra) are calibration history in `RESULTS.md`; final gate evidence is the six F runs above.

## Model identity and read-only execution
### Claude Opus5.6 xhigh
- Official Claude Code CLI **2.1.358** at `/tmp/hshen14_opus56_home/.local/bin/claude` (the shared2.1.323 predates this model), print mode, first-party default account, `--model claude-opus-5-6 --effort xhigh --allowedTools Read --output-format json`.
- `modelUsage` canonicalModel `claude-opus-5-6`, provider `firstParty`, `webSearchRequests=0`, `is_error=false` all3. Duration33.4/35.6/28.0s. Transcripts: each67 `Read` tool calls over34 unique paths—all inside the sanitized bundle—and no other tool. Output JSONs: `evidence/flagship_F/opus56_F_run{1,2,3}.json`; tool audit `opus56_F_tool_audit.txt`.
### GPT-6.3 Astra xhigh
- Codex CLI0.172.0, `--model gpt-6.3-astra`, `-c model_reasoning_effort="xhigh"`, read-only sandbox,33 `--image=` attachments E01–E09,Q01–Q24 in fixed order, no web tool. Each run is a fresh process/session. Logs show model `gpt-6.3-astra`, reasoning effort `xhigh`; tokens used47,710/52,721/45,174. Transcript audit: each session has33 local images and zero tool/web calls. Raw last message and logs: `evidence/flagship_F/gpt63_F_run{1,2,3}.{txt,log}` and `gpt63_tool_audit.txt`.

## Reproduction record
- Normalized metrics: `evidence/flagship_F/flagship_F_summary.json`.
- Sanitized bundle: instruction +33 assets only; no tests, ground truth, authoring, or internet.
- Exact scorer: task `tests/evaluate.py`; random exact24 probability3^-24≈3.54×10^-12; constant label0; text-only flagship GPT6.3 baseline0 (raw invalid; tolerantly10/24, exact0).
- Trained baselines: best seed23/24,3-seed ensemble21/24, all27 seeds .75–.958; none passes exact24. This documents the visual signal and the frontier/human gap.
- Oracle ground truth is the independent physical buoy measurement mapping; paired calibration details and flagships show the cue is visible. No human ratings are used.
