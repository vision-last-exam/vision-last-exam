<!-- PREVIEW DRAFT: active once merged into main. -->

## Summary

<!-- Short summary of the task or fix. Link related Issues with `Fixes #<num>` or `Part of #<num>`. -->

- **Type:** [ ] New Task (`1 PR = 1 Task`)  /  [ ] Task Fix (`task-fix`, batched by defect class)  /  [ ] Infra / Docs
- **Task ID(s):** ``
- **HF Asset PR (only if media > 30 MiB via `scripts/stage_large_assets.py`):** `N/A`

## Checklist

<!-- For Infra/Docs PRs, skip the task-specific items below and check only the final two items. -->

- [ ] *(Task PRs)* `python3 scripts/validate_tasks.py tasks/<task-id>` passes with `0 errors`.
- [ ] *(Task PRs)* `harbor run -p tasks/<task-id> --agent oracle` (`= 1.0`) and `--agent nop` (`= 0.0`) pass.
- [ ] *(Task PRs)* All tolerances, units, and schema rules in `tests/evaluate.py` are stated in `instruction.md` (no leaked GT values in examples), and invalid JSON exits `0` with `reward = 0`.
- [ ] *(Task PRs)* Media is uncompressed, `<= 30 MiB` total in Git (or staged via `scripts/stage_large_assets.py`), stripped of URLs/IDs/GPS/EXIF, and has `0` audio streams if `silent_video` / `audio_removed = true`.
- [ ] *(New Tasks)* Includes provenance and airgapped failure results from `>= 2` frontier models (no vendor-written work or undisclosed COI).
- [ ] **"Allow edits by maintainers"** is checked on this PR (on personal forks where available).
- [ ] **AI usage disclosure** (tools/models used and what the human verified):
