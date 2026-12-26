---
name: vle-review-pr
description: >-
  Use this skill when reviewing, auditing, or triaging a task Pull Request in
  vision-last-exam (e.g., "审一下 PR #8", "review PR 9", or checking a contributed
  Harbor 1.4 task before merge).
---

# VLE Task PR Review Runbook

Follow these steps when reviewing Pull Request `#<PR_NUMBER>` in `vision-last-exam`. Do **not** merge, approve, or post GitHub comments unless explicitly instructed by the maintainer after reading your report.

> **Scope note:** This skill currently assists with **non-design engineering checks** (PR scope, code safety, schema/format, and common `evaluate.py` edge-case bugs). If a PR touches **task design or principle-level issues** (grading semantics, prompt/calibration ambiguity, or dataset/ground-truth disputes), flag it for **human-eye inspection** and hold it as a TODO for core-team decision instead of approving/merging.

## Step 1: Inspect PR Scope & Queue Policy

```bash
gh pr view <PR_NUMBER> --repo vision-last-exam/vision-last-exam --json number,title,headRefOid,labels,reviews,statusCheckRollup
gh pr diff <PR_NUMBER> --repo vision-last-exam/vision-last-exam --name-only
```

Check:
- **New task (`new-task`):** modifies only one new `tasks/<task-id>/` directory (`1 PR = 1 Task`) and no outer repo files.
- **Existing task repair (`task-fix`):** modifies only existing `v0.1` task directories in [registry.json](../../../registry.json) (same-class multi-task batching is allowed; mixing new tasks and frozen tasks is not). Confirm it preserves ground truth, media, and intended `v0.1` grading semantics.
- **Directory whitelist:** uses only `task.toml`, `instruction.md`, optional `NOTICE`, `environment/`, `solution/`, `tests/`, and optional `authoring/`.
- **Two-reviewer gate:** note whether CI is green on the current head SHA and how many of the 2 required approvals (`2 / 2`) are already present.

## Step 2: Check Out & Run Static Validator

```bash
gh pr checkout <PR_NUMBER>
git sparse-checkout add "/tasks/<task-id>/environment/assets/**" 2>/dev/null || true
python3 scripts/validate_tasks.py "tasks/<task-id>"
# For batched multi-task `task-fix` PRs, run the full diff gate instead:
python3 scripts/validate_tasks.py --pr-base origin/main
```

See [validate_tasks.py](../../../scripts/validate_tasks.py) for the 30 MiB Git cap (`stage_large_assets.py` for `> 30 MiB`), `task.toml` schema, `Dockerfile` portability, offline binary `{0, 1}` rules, and `ffprobe` / EXIF anti-leak checks.

## Step 3: Human-Level Alignment, Difficulty & Anti-Cheat Audit

Read `task.toml`, `instruction.md`, `environment/Dockerfile`, `solution/solve.sh`, `tests/test.sh`, `tests/evaluate.py`, and any `authoring/` files in full before running containers:

1. **Code safety:** Confirm no network, credential, or host-escape commands exist in `Dockerfile`, `solve.sh`, `test.sh`, or `evaluate.py`. Exception: `environment/Dockerfile` may fetch `> 30 MiB` task media at image build time from `https://huggingface.co/datasets/vision-last-exam/vle-assets/resolve/<40-char-sha>/tasks/<task-id>/...` when verified by `sha256sum -c -`.
2. **Instruction <-> Verifier alignment & edge-case checks:**
   - Every JSON key, type, unit, coordinate frame, completeness/bijection rule, and tolerance enforced in `tests/evaluate.py` must be stated in `instruction.md` with no leaked ground-truth numbers in examples.
   - `reward.txt` must be strictly `{0, 1}` (no `reward.json`); malformed JSON or wrong types must exit `0` with `reward = 0`.
   - Check for common grading bugs: rounding before threshold comparison, inclusive boundary (`<=` / `>=`) float flips, accepting incomplete items, duplicate JSON keys, whitespace-trimmed key collisions, or extra entries breaking 1-to-1 bijections.
3. **Solvability, anti-shortcut, non-saturation & provenance** (see [docs/TASK_DESIGN.md](../../../docs/TASK_DESIGN.md)):
   - Verify the task is physically/mathematically solvable under airgapped execution (`web_search = 0`) and includes a closed 3–4 sentence `Solvability Reason`.
   - Check that `tests/gt.*` has no exploitable label-order pattern and a blind text-only baseline scores `0` (random-guess pass rate `< 5%`).
   - For new tasks, check that failure evidence on `>= 1` flagship model (`Claude Opus 5.6 xhigh` or `GPT-6.3 Astra xhigh`) is provided (confirming visual/reasoning failure rather than prompt ambiguity).
   - Verify `[metadata]` provenance/license, `face_policy`, and that `/workspace/` filenames and payloads do not leak answers.

## Step 4: Containerized Harbor Oracle & Nop Check

If CI's `harbor-oracle` job has not already passed on the current head SHA (or if re-verifying locally):

```bash
harbor run -p "tasks/<task-id>" --agent oracle --env docker   # must score 1.0
harbor run -p "tasks/<task-id>" --agent nop --env docker      # must score 0.0
```

## Step 5: Concise Output Format (<= 12 lines)

Return only:
1. **Verdict:** `APPROVE` / `REQUEST CHANGES` / `SPLIT OR REJECT`
2. **Gate Results:** `validate_tasks.py` + `harbor oracle/nop` + current approval count (`k / 2`)
3. **Blocking Issues** (`file:line`): exact schema, license, leak, solvability, or instruction-verifier mismatch items
4. **Draft Reply:** short, direct comment ready for the maintainer to paste on GitHub
