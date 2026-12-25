---
name: vle-review-pr
description: >-
  Use this skill when reviewing, auditing, or triaging a task Pull Request in
  vision-last-exam (e.g., "审一下 PR #8", "review PR 9", or checking a contributed
  Harbor 1.4 task before merge).
---

# VLE Task PR Review Runbook

Follow these steps when reviewing Pull Request `#<PR_NUMBER>` in `vision-last-exam`. Do **not** merge the PR or post GitHub review comments automatically unless explicitly instructed by the maintainer after reading your report.

## Step 1: Inspect PR Scope & CI Status

```bash
gh pr view <PR_NUMBER> --repo vision-last-exam/vision-last-exam
gh pr diff <PR_NUMBER> --repo vision-last-exam/vision-last-exam --name-only
```

Check:
- `1 PR = 1 Task`: modifies only one `tasks/<task-id>/` directory.
- Does not modify any frozen `v0.1` task in [registry.json](../../../registry.json) unless labeled `task-fix`.
- Uses only Harbor 1.4 directories (`environment/`, `solution/`, `tests/`, optional `authoring/`).

## Step 2: Check Out & Run Static Validator

```bash
gh pr checkout <PR_NUMBER>
git sparse-checkout add "tasks/<task-id>" 2>/dev/null || true
python3 scripts/validate_tasks.py "tasks/<task-id>"
```

See [validate_tasks.py](../../../scripts/validate_tasks.py) for the exact 30 MiB Git cap, `task.toml` schema, `Dockerfile` portability, offline binary `{0, 1}` verifier rules, and `ffprobe` / EXIF anti-leakage checks.

## Step 3: Human-Level Alignment & Anti-Cheat Audit

Read `task.toml`, `instruction.md`, `environment/Dockerfile`, `solution/solve.sh`, `tests/test.sh`, `tests/evaluate.py`, and any `authoring/` provenance files in full before running containers:

1. **Code safety**: Confirm no malicious network/credential/host-escape commands exist in `Dockerfile`, `solve.sh`, `test.sh`, or `evaluate.py`.
2. **Instruction <-> Verifier alignment**:
   - Every JSON key, type, unit, sign convention, coordinate frame, and rounding/tolerance expectation enforced in `tests/evaluate.py` must be stated clearly in `instruction.md`.
   - Confirm `reward.txt` is strictly binary `{0, 1}` (continuous metrics go only in `report.json`).
   - Confirm tolerances exclude trivial constant/heuristic guesses while accommodating legitimate measurement noise.
3. **Anti-cheating & provenance**:
   - Confirm `/workspace/` filenames and JSON payloads do not leak ground-truth IDs or ordering hints.
   - Verify `[metadata].source_platform`, `source_id`, and `source_license` point to an authentic, redistributable source and comply with `face_policy` (`strict_zero_face` by default).

## Step 4: Containerized Harbor Oracle & Nop Check

If CI's `harbor-oracle` job has not already passed on the current head SHA (or if re-verifying locally):

```bash
harbor run -p "tasks/<task-id>" --agent oracle --env docker   # must score reward = 1.0
harbor run -p "tasks/<task-id>" --agent nop --env docker      # must score reward = 0.0
```

## Step 5: Concise Output Format (<= 12 lines)

Return only:
1. **Verdict**: `APPROVE` / `REQUEST CHANGES` / `SPLIT OR REJECT`
2. **Gate Results**: `validate_tasks.py` + `harbor oracle/nop` status
3. **Blocking Issues** (`file:line`): exact schema, license, leak, or instruction-verifier mismatch items
4. **Draft Reply**: concise comment ready for the maintainer to paste on GitHub
