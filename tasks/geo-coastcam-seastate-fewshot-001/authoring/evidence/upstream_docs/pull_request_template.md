## Summary

<!-- Short summary of the task or fix. Link related Issues with `Fixes #<num>` or `Part of #<num>`. See docs/CONTRIBUTING.md and docs/TASK_DESIGN.md. -->

- **Type:** [ ] New Task (`1 PR = 1 Task`)  /  [ ] Task Fix (`task-fix`, batched by defect class)  /  [ ] Infra / Docs
- **Task ID(s):** ``
- **Domain / Capability & Novelty (New Tasks):** ``
- **HF Asset PR (only if media > 30 MiB via `scripts/stage_large_assets.py`):** `N/A`

### Solvability, Ground Truth Provenance & Frontier Failure (New Tasks — required before reviewer assignment; skip for Fix / Infra PRs)

<!-- 3–4 sentences: (1) decisive frames/regions/bands, (2) extraction & derivation chain, (3) uniqueness & why tolerance exceeds observation error. Editing this PR description automatically re-runs queue routing without re-running CI. -->
- **Solvability Reason:**
<!-- Independent objective GT source (sensor reading, official score, unedited post-cut reveal, calibrated instrument, or authoritative gold standard; subjective estimates and LLM pseudo-labels are not accepted). -->
- **Ground Truth Provenance:**
<!-- Airgapped failure log/summary on >= 1 flagship model (Claude Opus 5.6 xhigh or GPT-6.3 Astra xhigh) confirming visual/reasoning bottleneck rather than prompt ambiguity. -->
- **Frontier Model Failure:**

## Checklist

<!-- For Infra/Docs PRs, skip the task-specific items below and check only the final two items. -->

- [ ] *(Task PRs)* `python3 scripts/validate_tasks.py tasks/<task-id>` passes with `0 errors`.
- [ ] *(Task PRs)* `harbor run -p tasks/<task-id> --agent oracle` (`= 1.0`) and `--agent nop` (`= 0.0`) pass.
- [ ] *(Task PRs)* All tolerances, units, and schema rules in `tests/evaluate.py` are stated in `instruction.md` (no leaked GT values in examples), and invalid JSON exits `0` with `reward = 0`.
- [ ] *(Task PRs)* Media is uncompressed, `<= 30 MiB` total in Git (or staged via `scripts/stage_large_assets.py`), stripped of URLs/IDs/GPS/EXIF, and has `0` audio streams if `silent_video` / `audio_removed = true`.
- [ ] *(New Tasks)* Meets [docs/TASK_DESIGN.md](https://github.com/vision-last-exam/vision-last-exam/blob/main/docs/TASK_DESIGN.md) (originality / no near-duplicate variants, random-guess chance `< 5%`, `Solvability Reason`, airgapped failure on `>= 1` flagship model, no vendor-written work or undisclosed COI).
- [ ] **"Allow edits by maintainers"** is checked on this PR (on personal forks where available).
- [ ] **AI usage disclosure** (tools/models used and what the human verified):
