<!-- PREVIEW DRAFT: Sits on Infra-Governance for review; active once merged into main. -->

## Summary

<!-- Briefly describe the task or fix. If addressing an Issue, write `Fixes #<issue>` or `Part of #<issue>`. -->

- **Contribution Type:** [ ] New Task (`1 PR = 1 Task`)  /  [ ] Existing Task Fix (`task-fix`, batch same-class fixes)  /  [ ] Infra / Docs
- **Task ID(s):** ``
- **HF Asset PR (only if media > 30 MiB via `scripts/stage_large_assets.py`):** `N/A`

## Pre-Submission Checklist

- [ ] `python3 scripts/validate_tasks.py tasks/<task-id>` passes locally with `0 errors`.
- [ ] Container check passes: `harbor run -p tasks/<task-id> --agent oracle` (`= 1.0`) and `--agent nop` (`= 0.0`).
- [ ] Every tolerance, schema rule, and unit enforced in `tests/evaluate.py` is stated in `instruction.md`, with **no leaked GT numbers** in examples, and malformed JSON safely exits `0` with `reward = 0`.
- [ ] Media is uncompressed, `<= 30 MiB` in Git (or staged via `scripts/stage_large_assets.py` to `vision-last-exam/vle-assets`), stripped of URLs/IDs/GPS/EXIF metadata, and has `0` audio streams if `silent_video` / `audio_removed = true`.
- [ ] For new tasks: ground-truth provenance and airgapped failure results on **>= 2 frontier models** are included below or in `authoring/` (no commercial data-vendor authorship or undisclosed COI).
- [ ] **"Allow edits by maintainers"** is enabled on this PR.
- [ ] **AI assistance disclosure** (tools/models used, and what was human-verified):
