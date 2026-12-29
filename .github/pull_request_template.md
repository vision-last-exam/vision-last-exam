## Summary

<!-- Short summary of the task or fix. Link related Issues with `Fixes #<num>` or `Part of #<num>`. See docs/CONTRIBUTING.md and docs/TASK_DESIGN.md. -->

- **Type:** [ ] New Task (`1 PR = 1 Task`)  /  [ ] Task Fix (`task-fix`, batched by defect class)  /  [ ] Infra / Docs
- **Task ID(s):** ``
- **Domain / Capability & Novelty (New Tasks):** ``
- **HF Asset PR (only if media > 30 MiB via `scripts/stage_large_assets.py`):** `N/A`

### Solvability, Ground Truth Provenance & Frontier Self-Evaluation (New Tasks — skip for Fix / Infra PRs)

<!-- 3–4 sentences (or link to authoring/ docs): (1) decisive frames/regions/bands, (2) extraction & derivation chain, (3) uniqueness & why tolerance exceeds observation error. Editing this PR description automatically re-runs queue routing without re-running CI. -->
- **Solvability Reason:**
<!-- Independent objective GT source (real-world captures/recordings strongly preferred; controlled physical simulations discussed individually; subjective estimates and LLM pseudo-labels are not accepted). -->
- **Ground Truth Provenance:**
<!-- Self-evaluation on >= 1 mainstream frontier model (GPT, Claude, Gemini, Qwen, etc.; note model name, airgapped status, and outcome; multi-item tasks must also give per-item accuracy, X/N correct). Reward=0 failure is encouraged; if solved but you still believe the task has a strong visual bottleneck, explain why and submit for review. -->
- **Frontier Model Self-Evaluation:**

## Checklist

<!-- For Infra/Docs PRs, skip the task-specific items below and check only the final two items. -->

- [ ] *(Task PRs)* `python3 scripts/validate_tasks.py tasks/<task-id>` passes with `0 errors`.
- [ ] *(Task PRs)* `harbor run -p tasks/<task-id> --agent oracle` (`= 1.0`) and `--agent nop` (`= 0.0`) pass.
- [ ] *(Task PRs)* All tolerances, units, and schema rules in `tests/evaluate.py` are stated in `instruction.md` (no leaked GT values in examples), and invalid JSON exits `0` with `reward = 0`.
- [ ] *(Task PRs)* Media is uncompressed, `<= 30 MiB` total in Git (or staged via `scripts/stage_large_assets.py`), stripped of URLs/IDs/GPS/EXIF, and has `0` audio streams if `silent_video` / `audio_removed = true`.
- [ ] *(New Tasks)* Meets [docs/TASK_DESIGN.md](https://github.com/vision-last-exam/vision-last-exam/blob/main/docs/TASK_DESIGN.md) (originality / no pure reskins, random-guess chance `< 5%`, `Solvability Reason`, self-evaluation on `>= 1` mainstream frontier model, no vendor-written work or undisclosed COI).
- [ ] **"Allow edits by maintainers"** is checked on this PR (on personal forks where available).
- [ ] **AI usage disclosure** (tools/models used and what the human verified):
