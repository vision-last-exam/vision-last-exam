---
name: vle-review-pr
description: >-
  Use this skill when reviewing, auditing, or triaging a task Pull Request in
  vision-last-exam (e.g., "审一下 PR #8", "review PR 9", or checking a contributed
  Harbor 1.4 task or task-fix PR before merge).
---

# VLE Task PR Review Runbook

Follow these steps when reviewing Pull Request `#<PR_NUMBER>` in `vision-last-exam`. Do **not** merge, approve, or post GitHub comments unless explicitly instructed by the maintainer after reading your report.

> **Scope & human-in-the-loop rule:** This skill supports two review modes—**`task-fix`** (engineering & frozen-baseline integrity) and **`new-task`** (engineering + structured 4-dimension pre-screen against [docs/TASK_DESIGN.md](../../../docs/TASK_DESIGN.md) and the shared pre-screen rubric [references/prescreen_rubric.md](references/prescreen_rubric.md)). If the PR sticky card already includes an automated API pre-screen report (from `scripts/ai_prescreen_pr.py`), inspect its findings first instead of repeating mechanical checks, and focus your effort on **Part B advisory risks and direct human-eye inspection of raw media, physical solvability, and genuine difficulty**.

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
# Zero-API pre-screen (prompt leak, label periodicity, motion score & first+last-frame 3x3 contact sheet):
python3 scripts/prescreen_media.py "tasks/<task-id>"
# Optional GPT API 5-pillar pre-screen (requires OPENAI_API_KEY; follows references/prescreen_rubric.md):
# python3 scripts/ai_prescreen_pr.py --prs <PR_NUMBER> --dry-run
# For batched multi-task `task-fix` PRs, run the full diff gate instead:
python3 scripts/validate_tasks.py --pr-base origin/main
```

See [validate_tasks.py](../../../scripts/validate_tasks.py) for the 30 MiB Git cap (`stage_large_assets.py` for `> 30 MiB`), `task.toml` schema, `Dockerfile` portability, offline binary `{0, 1}` rules, and `ffprobe` / EXIF anti-leak checks.

## Step 3: Code Safety & Verifier Robustness (Both Modes)

Read `task.toml`, `instruction.md`, `environment/Dockerfile`, `solution/solve.sh`, `tests/test.sh`, `tests/evaluate.py`, and any `authoring/` files in full before running containers:

1. **Code safety:** Confirm no network, credential, or host-escape commands exist in `Dockerfile`, `solve.sh`, `test.sh`, or `evaluate.py`. Exception: `environment/Dockerfile` may fetch `> 30 MiB` media at image build time from `https://huggingface.co/datasets/vision-last-exam/vle-assets/resolve/<40-char-sha>/tasks/<task-id>/...` when verified by `sha256sum -c -`.
2. **Instruction <-> Verifier alignment:** Every JSON key, type, unit, coordinate frame, completeness/bijection rule, and tolerance enforced in `tests/evaluate.py` must match `instruction.md` verbatim, with synthetic placeholders (never real GT values) in prompt examples.
3. **Strict binary `{0, 1}` & verifier robustness:**
   - Must write `reward.txt` (`0` or `1`, never `reward.json`).
   - **Blocking — crash-free malformed & strict JSON handling (verified by CI on new tasks):** Missing/empty files, bad JSON, missing fields, wrong types, `null`/`NaN`/`Infinity`, and duplicate JSON keys (new tasks; frozen `v0.1` exempted unless hardened) must exit `0` with `reward = 0`.
   - **Advisory recommendations (do not block approval alone unless causing real scoring failure):** Bijection exact key-set completeness, whitespace-colliding JSON key rejection, and avoiding pre-threshold `round()` float drift on inclusive boundaries.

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
   - **Frontier self-evaluation ([TASK_DESIGN.md §2.2](../../../docs/TASK_DESIGN.md#22-frontier-model-self-evaluation)):** Check PR description and `authoring/` for a self-evaluation on **>= 1 mainstream frontier model** (GPT, Claude, Gemini, Qwen, etc.—do **not** require a specific vendor or `xhigh` tier). For multi-item or N-image classification/batch tasks, confirm per-item accuracy / failure breakdown (`X/N`) is disclosed rather than only aggregate `reward = 0`. `reward = 0` failure is strongly encouraged, but **do not auto-reject merely because a tested model solved it**—if the author presents a strong quality/bottleneck rationale, evaluate the task on its scientific merits (consider `[Borderline]` if appropriate).
3. **Theoretical Solvability & Objective GT (§3):**
   - Audit the PR's (or `authoring/`'s) 3–4 sentence **`Solvability Reason`** for all 3 elements: (a) decisive frames/regions/bands, (b) extraction & derivation chain, (c) uniqueness and why tolerance exceeds observation error. Flag vague claims or the 4 unsolvable physical anti-patterns.
   - Verify GT provenance originates from objective measurements/records, not subjective estimates or LLM pseudo-labels. Real-world captures and scientific recordings are strongly preferred; controlled physical/psychophysical simulations are not banned outright, but should be discussed carefully for physical realism and visual necessity.
4. **Anti-Cheat, Sidecar Shortcuts, & Low Random Baseline (§4):**
   - Confirm media/filename/EXIF sanitization, truly shuffled multi-item label order (blind text-only baseline = `0`), and discrete random-guess pass probability `< 5%`.
   - **5-Minute Active Shortcut & Classical-Baseline Probe (REQUIRED when applicable):**
     - **Sidecar metadata-only check:** Whenever `/workspace/` ships auxiliary `.json`, `.csv`, or `.txt` files alongside media (e.g., bounding boxes, region coordinates, timestamps, or manifests), actively test whether a quick 20-line script reading **only** `instruction.md` and those non-media files (0 image/video/audio pixels opened) recovers `reward = 1`. If yes → **`[Reject]`** under `§2.1` & `§4.1`.
     - **Classical CV / ML template & saturated static-classification check (respecting the tool-use boundary in `§2.1 #2, #5`):** Using OpenCV/Python as an inspection/physics instrument is allowed—do **not** reject a task merely because it is a CV/microscopy/tracking task or has a bespoke physics/signal script. Instead, test whether a **standard supervised tabular ML classifier/regressor** (patch/summary features + RF/KNN/SVM/Ridge/GP on provided anchors) or a **generic, untuned classical CV template** reliably achieves `reward = 1` across wide parameters, OR whether a static multi-image classification wrapper (`N` independent still photos without cross-image geometric/3D/physical coupling) already achieves **`>= 75%`** per-item accuracy and relies on all-N exact-match stacking (`p^N`) → if yes, **`[Reject]`** under `§2.1 #2 / #5`. On `audio_visual` tasks, also verify audio-only and MP4/AAC packet-size shortcuts score `0`. For bespoke physics/signal-script middle-ground tasks, check `authoring/` for **sample reverse-filtering / test-set co-tuning** and confirm flagship models with code execution still fail (`reward = 0`; prioritize visually irreducible tasks over scriptable ones for `[Strong Accept]` vs `[Borderline]`).
5. **Anti-Slop Red-Flag Checklist** *(keep calibrated with "Issue Severity & Review Calibration" above—flag only concrete, verifiable defects)*:
   - **Cheap fake / pseudo-video media:** Low-effort matplotlib/PIL/static-image canvases disguised as real-world capture (check the 3×3 contact sheet from `scripts/prescreen_media.py`).
   - **Hand-wavy `Solvability Reason`:** buzzword-heavy claims lacking concrete timestamps/frames, observable physical cues, derivation chain, or justification of tolerance.
   - **Prompt/order shortcut or trivial guessing:** literal GT labels copied into `instruction.md` examples, periodic label patterns, or `>= 5%` random-guess pass chance.
   - **Pure near-duplicate reskinning:** swapping media on an already-covered visual bottleneck without a qualitative change in perception/reasoning mechanism.
6. **Mandatory Human-Eye Handoff:** List the specific frames, clips, physical cues, and difficulty checks the human reviewer must inspect directly in the media (starting from the 3×3 contact sheet) before approving.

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
