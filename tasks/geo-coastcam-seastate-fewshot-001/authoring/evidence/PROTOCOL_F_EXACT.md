# VARIANT F PROTOCOL — final submission formulation under updated VLE rules (main 2ec26f6, fetched 12:21Z)

Status: **new pre-registered final-task formulation before flagship-model outcomes**, using updated official rules: new-task queue OPEN; difficulty gate = reward0 on >=1 flagship model (`Claude Opus 5.6 xhigh` or `GPT-6.3 Astra xhigh`) with visual/reasoning attribution; discrete multi-item classification requires exact all-items match; random pass <5%; strict key/duplicate/extra checks; instruction states all tolerances. Public released diagnostic frames but current official docs explicitly accept open scientific/public datasets with exact license; contamination disclosed. No human gate.

Frozen 2026-12-27T12:23:50Z UTC (20:23 CST). Upstream `vision-last-exam/vision-last-exam` main fetched independently at `2ec26f6d859ca602c8dd917e88cb5d426b281fb6`; docs/CONTRIBUTING.md, docs/TASK_DESIGN.md, .github/reviewers.toml, .github/pull_request_template.md reviewed. Earlier protocols C/D/E and all outcomes remain reported; F supersedes their relaxed threshold for submission readiness and uses required exact scoring.

## Why F
- Old C relaxed reward (recall>=.75, no 2-step errors) conflicts with updated TASK_DESIGN §4.3 requiring exact all-items match for discrete multi-item tasks. Old evaluator also ignored extra keys, conflicting with updated §4.3/§4.1. Updated rules also make ≥1 flagship model (`Claude Opus5.6 xhigh` OR `GPT-6.3 Astra xhigh`) sufficient for difficulty evidence and open the new-task queue. Earlier evidence on old models (GPT6-Astra, Claude5.5) is retained but cannot substitute for required exact flagship model names.
- F uses the cleaner compact numeric-Hs task instruction (recommended by independent Codex critique; E was fair workable but old relaxed threshold too easy for both old models) with **all-24 exact** required scoring and strict key handling. Same assets/gt as C post-A1; no item selection, no threshold tuning beyond mandatory official rule change.

## Data, labels, assets, ground truth (unchanged)
Same C post-A1 33 JPEGs/commit26dfa25: USGS CoastCam Unalakleet c1 public released CoastCam-SeaState v1; 9 labelled exemplars E01–E09 (3 each), 24 neutral queries Q01–Q24 (8 each). True classes: SMOOTH = WMO2 (0.10<Hs≤0.50m); SLIGHT=WMO3 (0.50<Hs≤1.25); MODERATE=WMO4 (1.25<Hs≤2.50). Objective physical buoy Hs; no human/captain gate. Public released data, not fresh/unpublished; official docs accept open scientific/public datasets with exact license and attribution. Airgapped execution; web_search=0. Source/license/face audits to remain authoring evidence.

## Frozen FINAL instruction for F (solver-visible exact text; reader bundles map `/workspace/assets` to assets/)
```
You will classify the sea state shown in 24 coastal camera photos. All photos come from the same fixed shore camera. Sea-state grades use nearby-buoy significant wave height Hs (metres): SMOOTH (WMO2): 0.10 < Hs ≤ 0.50; SLIGHT (WMO3): 0.50 < Hs ≤ 1.25; MODERATE (WMO4): 1.25 < Hs ≤ 2.50. Visual guides: SMOOTH — small wavelets, no breaking crests/whitecaps; SLIGHT — short waves, perhaps scattered whitecaps/small breakers; MODERATE — larger waves, more whitecaps and breaking waves/foam. These guides are illustrative, not strict pixel rules.

Labelled examples (3 per type):
- E01,E02,E03 → SMOOTH: /workspace/assets/E01.jpg,/workspace/assets/E02.jpg,/workspace/assets/E03.jpg
- E04,E05,E06 → SLIGHT: /workspace/assets/E04.jpg,/workspace/assets/E05.jpg,/workspace/assets/E06.jpg
- E07,E08,E09 → MODERATE: /workspace/assets/E07.jpg,/workspace/assets/E08.jpg,/workspace/assets/E09.jpg

Queries: Q01–Q24 correspond respectively to /workspace/assets/Q01.jpg through /workspace/assets/Q24.jpg.

Write /workspace/answer.json as exactly one JSON object of the form {"answers": {"Q01": "<LABEL>", "Q02": "<LABEL>", ..., "Q24": "<LABEL>"}} where each <LABEL> is one literal accepted label: SMOOTH, SLIGHT, or MODERATE. Use exact uppercase labels with no surrounding whitespace; do not put pipes, alternatives, or ellipses inside a value. The top-level object must contain only the key "answers"; "answers" must contain exactly the 24 keys Q01–Q24, with no missing or extra keys. Duplicate JSON keys anywhere make the answer invalid. Missing, invalid, or extra entries award reward 0.

Scoring is deterministic and binary: reward is 1 if and only if the JSON is valid and obeys all key and label rules above, and all 24 labels exactly match the ground truth. Otherwise reward is 0. No partial credit.
```
Scorer: exact all 24 labels; any error/missing/extra/invalid/duplicate key =>0; no case normalization (exact uppercase); top-level exactly {"answers"}. Random guess pass probability for uniform independent labels = 3^-24 ≈3.54e-12 (<5%); constant label passes 0. Text-only baseline expected0.

## Flagship-model evaluation plan fixed before F outcomes
- Required official flagship: **GPT-6.3 Astra xhigh** via direct Codex CLI (`codex exec --model gpt-6.3-astra -c model_reasoning_effort="xhigh"`, read-only, sanitized bundle, images attached in order E01..E09,Q01..Q24) and/or **Claude Opus 5.6 xhigh** via fresh `claude -p --model claude-opus-5-6 --effort xhigh` read-only on sanitized bundle. Use exact model ids available in cache/config; record resolved/returned model/version logs. Airgapped independence: no web/search tools; cwd only sanitized assets; web search disabled/not exposed. We will run **3 independent fresh runs per flagship model** under F if access permits (at least 1 flagship failure required officially). If a model/account is unavailable, record exact error and still test the other flagship.
- Old non-flagship reader results (Claude5.5/GPT6-Astra, thresholds relaxed) are historical only, not the new official gate evidence. Re-run reachable trained baseline under exact scoring: any run with <24 fails; report accuracy/recall and exact-24 pass count; if none passes exact, disclose as solvability concern (not hide). Also report random/chance theoretical.
- Pre-set evidence for submission-ready review: at least one flagship model run under F scores reward0, failure solely visual adjacent-grade confusions on valid JSON all labels (not formatting/container timeout or instruction ambiguity); logs and all repeats reported; official validator/Harbor oracle=1/nop=0; provenance/license/privacy complete; position/novelty + 3–4 sentence Solvability Reason.
- No external push/PR/contact. If flagship passes all runs, F is too easy and report honestly; consider more principled difficulty design if time.

## Other tasks to update package for new main
- Rebase/port review task to upstream main2ec26f (new docs/pr template). Update task.toml capability to III. Super-Decoding per updated TASK_DESIGN (hidden physical state inference from surface); update reward_rule/instruction/evaluator/gt to exact24/strict keys. Add `authoring/FLAGSHIP_FAILURE.md` logs/attribution; update PR body per updated template with positioning/novelty, Solvability Reason, Frontier Model Failure, AI-use disclosure, checklists. Re-run validator/Harbor oracle/nop/tests. Recheck stale references to PR template/old queue.
