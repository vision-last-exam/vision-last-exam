---
name: vle-review-pr
description: >-
  Use this skill when reviewing, auditing, or triaging a task Pull Request in
  vision-last-exam (e.g., "审一下 PR #8", "review PR 9", or checking a contributed
  Harbor 1.4 task or task-fix PR before merge).
---

# VLE Task PR Review Runbook

Follow these steps when reviewing Pull Request `#<PR_NUMBER>` in `vision-last-exam`. Do **not** merge, approve, or post GitHub comments unless explicitly instructed by the maintainer after reading your report.

> **Scope & human-in-the-loop rule:** This skill supports two review modes—**`task-fix`** (engineering & frozen-baseline integrity) and **`new-task`** (engineering + structured 4-dimension pre-screen against [docs/TASK_DESIGN.md](../../../docs/TASK_DESIGN.md)). For **`new-task`** PRs or any PR touching grading semantics, media, or ground truth, the agent only pre-screens: **final verification of raw media, physical solvability, and genuine difficulty always requires human-eye inspection** by the reviewer.

### Issue Severity & Review Calibration

- Distinguish blocking issues from non-blocking suggestions. Minor suggestions alone should not prevent approval.
- Blocking issues include incorrect ground truth, genuine ambiguity, broken scoring, answer leakage, missing mandatory evidence, and other violations that materially affect benchmark validity.
- Do not introduce additional acceptance requirements beyond the documented review standards.
- When severity is uncertain, explain the practical impact before recommending `Request changes`. Follow the mode-specific rules in Step 4 for mandatory requirements and frozen-baseline disputes.

## Step 1: Inspect PR Scope & Queue Policy

```bash
gh pr view <PR_NUMBER> --repo vision-last-exam/vision-last-exam --json number,title,headRefOid,labels,reviews,statusCheckRollup,body
gh pr diff <PR_NUMBER> --repo vision-last-exam/vision-last-exam --name-only
```

Check:
- **New task (`new-task`):** modifies only one new `tasks/<task-id>/` directory (`1 PR = 1 Task`) and no outer repo files.
- **Existing task repair (`task-fix`):** modifies only existing `v0.1` task directories in [registry.json](../../../registry.json) (same-class multi-task batching is allowed; mixing new tasks and frozen tasks is not).
- **Directory whitelist:** uses only `task.toml`, `instruction.md`, optional `NOTICE`, `environment/`, `solution/`, `tests/`, and optional `authoring/`.
- **Two-reviewer gate:** note whether CI is green on the current head SHA and how many eligible approvals (`k / 2`) exist on that commit.

## Step 2: Check Out & Run Static Validator

```bash
gh pr checkout <PR_NUMBER>
git sparse-checkout add "/tasks/<task-id>/environment/assets/**" 2>/dev/null || true
python3 scripts/validate_tasks.py "tasks/<task-id>"
# For batched multi-task `task-fix` PRs, run the full diff gate instead:
python3 scripts/validate_tasks.py --pr-base origin/main
```

See [validate_tasks.py](../../../scripts/validate_tasks.py) for the 30 MiB Git cap (`stage_large_assets.py` for `> 30 MiB`), `task.toml` schema, `Dockerfile` portability, offline binary `{0, 1}` rules, and `ffprobe` / EXIF anti-leak checks.

## Step 3: Code Safety & Verifier Robustness (Both Modes)

Read `task.toml`, `instruction.md`, `environment/Dockerfile`, `solution/solve.sh`, `tests/test.sh`, `tests/evaluate.py`, and any `authoring/` files in full before running containers:

1. **Code safety:** Confirm no network, credential, or host-escape commands exist in `Dockerfile`, `solve.sh`, `test.sh`, or `evaluate.py`. Exception: `environment/Dockerfile` may fetch `> 30 MiB` media at image build time from `https://huggingface.co/datasets/vision-last-exam/vle-assets/resolve/<40-char-sha>/tasks/<task-id>/...` when verified by `sha256sum -c -`.
2. **Instruction <-> Verifier alignment:** Every JSON key, type, unit, coordinate frame, completeness/bijection rule, and tolerance enforced in `tests/evaluate.py` must match `instruction.md` verbatim, with synthetic placeholders (never real GT values) in prompt examples.
3. **Strict binary `{0, 1}` & 4 mandatory edge-case checks:**
   - Must write `reward.txt` (`0` or `1`, never `reward.json`).
   - **Bijection completeness:** 1-to-1 mappings check exact key-set equality and distinct values (no ignored extra keys).
   - **Key uniqueness:** Reject duplicate JSON keys and whitespace-stripped key collisions (no order-dependent rewards).
   - **Inclusive boundary precision:** No pre-threshold `round()` or float drift flipping exact inclusive (`<=` / `>=`) boundary hits.
   - **Crash-free malformed handling:** Missing/empty files, bad JSON, missing fields, wrong types, and `null`/`NaN`/`Inf` exit `0` with `reward = 0`.

## Step 4: Mode-Specific Audit

### 4A. `task-fix` Mode (Frozen `v0.1` Baseline)

- Confirm the PR preserves frozen `v0.1` `environment/assets/`, `tests/gt*`, and intended grading/difficulty semantics.
- Verify minimal reproduction / regression coverage confirms the reported defect is fixed without breaking valid solutions or introducing leaks.
- If the PR alters ground truth, replaces media, rewrites matching/scoring semantics, or raises a solvability/design dispute, do **not** recommend `APPROVE`—return **`HOLD FOR V0.2`** for core-team triage.

### 4B. `new-task` Mode (4-Dimension Pre-Screen via [docs/TASK_DESIGN.md](../../../docs/TASK_DESIGN.md))

1. **Positioning & Originality (§1):**
   - Check `[metadata].domain` (matches real-world discipline, not recording device) and `[metadata].capability` (`Micro-Perception` vs `Hyper-Capacity` vs `Super-Decoding`—watch for common misclassifications into I/II that are actually III).
   - Search `registry.json` and `tasks/` for same-domain tasks to flag near-duplicate variants lacking a qualitative change in visual bottleneck or physical inference mechanism.
2. **Difficulty Threshold (§2):**
   - Check against the 5 disallowed human-difficulty patterns (explicit frame-step state collapse, routine static vision, prior/complexity shortcuts, pseudo hyper-capacity, off-the-shelf classical CV).
   - **Mandatory baseline for new tasks** ([TASK_DESIGN.md §2.2](../../../docs/TASK_DESIGN.md#22-frontier-unsolved)). Check the PR description and `authoring/` for at least one airgapped run (`web_search = 0`) with `reward = 0` on a model and effort level listed in §2.2 (currently `Claude Opus 5.6 xhigh` or `GPT-6.3 Astra xhigh`). One qualifying run is sufficient.
   - Verify that the failure log and brief attribution show a visual perception or physical reasoning failure. Prompt ambiguity, formatting errors, and timeouts do not qualify.
   - **If neither `Claude Opus 5.6` nor `GPT-6.3 Astra` has a qualifying failure record, the submission does not meet the mandatory baseline requirement and must receive `[Needs Fix]` → `Request changes`.**
3. **Theoretical Solvability & Objective GT (§3):**
   - Audit the PR's 3–4 sentence **`Solvability Reason`** for all 3 elements: (a) decisive frames/regions/bands, (b) extraction & derivation chain, (c) uniqueness and why tolerance exceeds observation error. Flag vague claims or the 4 unsolvable physical anti-patterns.
   - Verify GT provenance (`source_platform`, `source_id`, `source_license`, `face_policy`) originates from objective measurements/records, not subjective estimates or LLM pseudo-labels.
4. **Anti-Cheat & Low Random Baseline (§4):**
   - Confirm media/filename/EXIF sanitization, truly shuffled multi-item label order (blind text-only baseline = `0`), and discrete random-guess pass probability `< 5%`.
5. **Mandatory Human-Eye Handoff:** List the specific frames, clips, physical cues, and difficulty checks the human reviewer must inspect directly in the media before approving.

## Step 5: Containerized Harbor Oracle & Nop Check

If CI's `harbor-oracle` job has not already passed on the current head SHA (or if re-verifying locally):

```bash
harbor run -p "tasks/<task-id>" --agent oracle --env docker   # must score 1.0
harbor run -p "tasks/<task-id>" --agent nop --env docker      # must score 0.0
```

## Step 6: Concise Output Format (<= 16 lines)

Return only:
1. **Mode & Verdict:**
   - **`task-fix`:** `APPROVE` / `REQUEST CHANGES` / `HOLD FOR V0.2` (triggers `design-todo`)
   - **`new-task` (3-tier curation):**
     - `[Strong Accept]` (`Approve`) — high-originality, hard, clean task recommended for direct merge to `v0.2`
     - `[Borderline]` (`Approve` + add `v0.2-borderline` label) — meets all 4 criteria with no blocking issues, but held in the `v0.2` shortlist for comparative selection before release
     - `[Needs Fix]` (`Request changes`) — missing mandatory evidence (including §2.2) or a fixable blocking issue
     - `[Reject]` (`Request changes`) — a fundamental design issue such as a near-duplicate, an unsolvable task, or insufficient difficulty
2. **Gate Results:** `validate_tasks.py` + `harbor oracle/nop` + current approvals (`k / 2`)
3. **Blocking Issues** (`file:line`): exact scope, safety, verifier edge-case, leak, or `TASK_DESIGN.md` failures
4. **Human-Eye Checks:** *(new-task or borderline fix)* exact media/physics/difficulty items the reviewer must inspect directly
5. **Draft Reply:** short, direct GitHub comment starting with `[Strong Accept]` / `[Borderline]` / `[Needs Fix]` / `[Reject]` (for new tasks) ready to paste
