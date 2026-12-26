<!-- PREVIEW DRAFT: Not active on main until the contributing guidelines PR is finalized and merged. -->

## Summary

<!-- Briefly explain the task or fix. If addressing an Issue, write `Fixes #<issue>` or `Part of #<issue>`. -->

- **Contribution Type:** [ ] New Task (`1 PR = 1 Task`)  /  [ ] Existing Task Fix (`task-fix`, batch same-class fixes)  /  [ ] Infra / Docs
- **Task ID(s):** ``

## Pre-Submission Checklist

- [ ] `python3 scripts/validate_tasks.py tasks/<task-id>` passes locally with `0 errors`.
- [ ] Container check passes: `harbor run -p tasks/<task-id> --agent oracle` (`= 1.0`) and `--agent nop` (`= 0.0`).
- [ ] Every tolerance, schema rule, and unit enforced in `tests/evaluate.py` is stated in `instruction.md`, with **no leaked GT numbers** in examples, and malformed JSON safely scores `0` (`exit 0`).
- [ ] Media assets are uncompressed, `<= 30 MiB` in Git (or hosted on `vision-last-exam/vle-assets`), stripped of URLs/IDs/GPS/EXIF metadata, and contain `0` audio streams if `silent_video` / `audio_removed = true`.
- [ ] Ground-truth provenance and (for new tasks) frontier-model failure analysis are documented in the PR body or `authoring/`, with no commercial data-vendor or undisclosed COI issues.
- [ ] **"Allow edits by maintainers"** is enabled on this PR.
- [ ] **AI assistance disclosure** (tools/models used, and what was human-verified):
