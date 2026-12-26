> **[PREVIEW / UNPUBLISHED DRAFT]** This document sits on the `Infra-Governance` branch for internal team review and becomes active once merged into `main`.
>
> **Language / 语言:** **English** | [中文](CONTRIBUTING_zh.md)

# Contributing to Vision's Last Exam (VLE)

This guide defines the technical contract for new tasks, repairs to existing tasks, the two-reviewer workflow, and public contributor attribution.

## Core Rules

1. **Human ownership:** Coding agents may be used for scaffolding and tests, but the submitter must design the task, verify physical/domain solvability, write accurate PR/Issue descriptions, and disclose AI usage in the PR form. Unverified issues or PRs produced by automated repository scans will be closed.
2. **Enable "Allow edits by maintainers":** Keep this checkbox enabled on fork PRs so maintainers can push minor formatting fixes or post-merge attribution metadata without extra round-trips.
3. **PR scope:**
   - **New tasks (`1 PR = 1 Task`):** Each new-task PR adds exactly one `tasks/<task-id>/` directory and touches no existing tasks or outer repository files.
   - **Existing-task fixes (`task-fix`):** Batch mechanical verifier or metadata fixes of the same defect class across existing tasks into a **single `task-fix` Issue / PR** rather than opening separate per-task PRs.
4. **Originality & COI:** Tasks written for hire by commercial data vendors are not accepted. Disclose any institutional conflict of interest up front, and remain reachable through the target release to help resolve edge cases during full benchmark runs.

---

## 1. Submitting a New Task (`new-task`)

Open a PR directly (or open an Issue first if you want early scope feedback). Check `tasks/` and open PRs first so `<task-id>` does not collide.

### 1.1 Directory Layout (Harbor 1.4)

Each task lives under `tasks/<domain-prefix>-<slug>-<3-digits>/` (e.g. `tasks/phys-interferogram-phase-001/`) and may contain **only** these top-level entries:

```text
tasks/<domain-prefix>-<slug>-<nnn>/
├── task.toml              # Harbor 1.4 config + [metadata] taxonomy & provenance
├── instruction.md         # Prompt with explicit /workspace/... paths, schema & pass rules
├── NOTICE                 # Optional third-party media attribution & license text
├── environment/
│   ├── Dockerfile         # Multi-arch image build (runtime dependencies + input media only)
│   └── assets/            # Uncompressed media (<= 30 MiB in Git; see 1.3 for > 30 MiB)
├── solution/
│   └── solve.sh           # Reference oracle (may invoke helper scripts; must score 1)
├── tests/
│   ├── test.sh            # Offline grading entrypoint writing reward.txt & report.json
│   ├── evaluate.py        # Offline deterministic binary {0, 1} grader
│   └── gt.json            # Ground truth (e.g. gt.json or masks/, never copied into environment/)
└── authoring/             # Optional calibration scripts, provenance notes & frontier run logs
```

- Under `environment/`, only `Dockerfile` and unpacked files in `environment/assets/` are allowed. Archives (`.zip`, `.tar`, `.7z`, `.rar`) and filenames containing `gt`, `ground_truth`, `answer`, or `solution` are rejected.
- `Dockerfile`, `solution/solve.sh`, and `tests/test.sh` must use **Linux `LF` line endings**.

### 1.2 Minimal Reference Templates (`task.toml`, `Dockerfile`, `test.sh`)

```toml
schema_version = "1.4"
artifacts = [{ source = "/workspace/answer.json", destination = "answer.json" }]

[task]
name = "vle/<task-id>"
version = "0.1.0"
description = "One-line task summary"
keywords = ["vle", "<domain-prefix>", "<topic>"]

[metadata]
benchmark = "Vision's Last Exam (VLE)"
domain = "D01 Physical Sciences"          # Must match the 12-domain table below verbatim
capability = "I. Micro-Perception"        # I. Micro-Perception | II. Hyper-Capacity | III. Super-Decoding
modality = "silent_video"                 # silent_video | audio_visual | multi_image
source_platform = "zenodo"
source_id = "10.5281/zenodo.1234567"
source_license = "CC-BY-4.0"
face_policy = "strict_zero_face"
audio_removed = true                      # true for silent_video; false for audio_visual
video_resolution = "1920x1080"            # For multi_image, set image_count & image_resolution instead
video_fps = 30
video_duration_sec = 15.0
reward_rule = "binary {0, 1}: exact pass condition"

[agent]
timeout_sec = 7200                        # Allowed: 300 .. 10800

[environment]
build_timeout_sec = 600                   # Allowed: 60 .. 1800
cpus = 4                                  # Allowed: 1 .. 8
memory_mb = 8192                          # Allowed: 1024 .. 16384
storage_mb = 10240                        # Allowed: 1024 .. 20480
workdir = "/workspace"
network_mode = "public"                   # Required by Harbor scheduler; airgapping is enforced externally

[verifier]
timeout_sec = 120                         # Allowed: 10 .. 600
environment_mode = "shared"
user = "root"
```

- **12 Domain Prefixes & Exact `[metadata].domain` Values:**

| Prefix | `[metadata].domain` | Prefix | `[metadata].domain` |
| :--- | :--- | :--- | :--- |
| `phys` | `"D01 Physical Sciences"` | `sport` | `"D07 Competitive Sports"` |
| `med` | `"D02 Clinical Medicine"` | `game` | `"D08 Games & Magic"` |
| `bio` | `"D03 Life Sciences & Agri-Food"` | `music` | `"D09 Music & Acoustics"` |
| `ind` | `"D04 Industrial Engineering"` | `art` | `"D10 Arts & Media"` |
| `geo` | `"D05 Civil & Earth Sciences"` | `comm` | `"D11 Human Communication"` |
| `trans` | `"D06 Transportation & Aerospace"` | `forensics` | `"D12 Forensics & Authentication"` |

- **`[metadata].face_policy` values:** `"strict_zero_face"` (default), or when justified in the PR: `"face_required_physiological"`, `"public_video_exception"`, `"public_speech_exception"`, `"public_broadcast_exception"`, `"public_film_exception"`.
- **Minimal `Dockerfile` & local-friendly `tests/test.sh`:**

```dockerfile
FROM python:3.11-slim
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /workspace
COPY assets/ /workspace/
CMD ["sleep", "infinity"]
```

```bash
#!/usr/bin/env bash
set -uo pipefail
tests_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
log_dir="${VLE_LOG_DIR:-/logs/verifier}"
mkdir -p "$log_dir" && rm -f "$log_dir/reward.txt" "$log_dir/report.json"
"${VLE_PYTHON:-python3}" "$tests_dir/evaluate.py" \
  --gt "$tests_dir/gt.json" --pred "$workspace/answer.json" \
  --reward "$log_dir/reward.txt" --report "$log_dir/report.json"
```

### 1.3 Large Media (`> 30 MiB`), Licensing & Anti-Leakage Rules

- **Seamless 30 MiB media split:**
  - **`<= 30 MiB`:** Commit unpacked files directly in `tasks/<task-id>/environment/assets/` (no Git LFS).
  - **`> 30 MiB`:** Do not commit large media to Git. Log in to any free Hugging Face account and run **one command**:
    ```bash
    pip install -U huggingface_hub && hf auth login   # once per machine
    python3 scripts/stage_large_assets.py tasks/<task-id> /path/to/local_media_dir --write-dockerfile
    ```
    The script opens an automated Dataset PR on [`vision-last-exam/vle-assets`](https://huggingface.co/datasets/vision-last-exam/vle-assets) and writes the immutable `resolve/<commit_sha>/` fetch + `sha256sum -c` verification step directly into `environment/Dockerfile` (no maintainer permission needed; `harbor run` fetches and verifies assets automatically during image build and runs airgapped at evaluation time). Paste the printed HF PR link into your GitHub PR body.
- **Accepted licenses & takedown policy:**
  1. Original captures / lab recordings: `"Original-Capture-CC-BY-4.0"`;
  2. Open scientific or public datasets (Zenodo, Wikimedia, HF, etc.): exact permissive license (e.g. `"CC-BY-4.0"`, `"CC0-1.0"`, `"MIT"`) with required attribution in `NOTICE`;
  3. De-identified academic evaluation clips: `"YouTube-Standard-Academic-Research"` or `"Bilibili-Academic-Research"` under strict metadata stripping and zero-face compliance.
  - Placeholders (`unknown`, `unconfirmed`, `none`, `tbd`, `proprietary`, `all rights reserved`) are rejected. Rights holders may submit takedown or privacy requests via [GitHub Issues](https://github.com/vision-last-exam/vision-last-exam/issues/new) for prompt removal.
- **Metadata hygiene & grader constraints:**
  - Strip all URLs, video IDs (e.g. `BV1...`), titles, GPS tags, and EXIF/PNG text chunks from videos, audio, and images (`exiftool -all= ` / `ffmpeg -map_metadata -1`).
  - Tasks with `modality = "silent_video"` or `audio_removed = true` must have **0 audio streams** (and no standalone audio files).
  - `Dockerfile` must not pin `FROM --platform=...`, must not pin `apt-get install pkg=version`, and must never reference `solution/` or `tests/`.
  - `instruction.md` must disclose every tolerance, unit, coordinate frame, and boundary rule enforced in `evaluate.py`; **never put real ground-truth numbers in schema examples** (use `<number>` placeholders).
  - `evaluate.py` must be **100% offline and deterministic** (no network or LLM SDK imports), **must not write `reward.json`**, and must handle missing files, malformed JSON, wrong types, or duplicate/unexpected keys gracefully (`exit 0` with `reward = 0`).

### 1.4 Required Local Checks Before Opening a PR

```bash
# 1. Static structure, schema, code-safety, and media anti-leak validator
python3 scripts/validate_tasks.py tasks/<task-id>

# 2. Harbor container check (oracle must score 1.0, nop must score 0.0)
harbor run -p tasks/<task-id> --agent oracle
harbor run -p tasks/<task-id> --agent nop
```

Include airgapped failure-mode results from **at least 2 frontier multimodal models** in your PR description (or `authoring/`) to confirm the task is non-saturated and fails due to genuine visual limitations rather than prompt ambiguity.

---

## 2. Fixing Existing Tasks (`task-fix`)

`v0.1` (**122 tasks**, tree hashes locked in `registry.json`) is a frozen baseline:

- **In scope for `v0.1.x` (`task-fix`):** Deterministic verifier crash fixes, schema/decimal-boundary repairs, metadata fixes, or prompt threshold disclosures that **preserve ground truth, media assets, and intended grading semantics**.
- **Deferred to `v0.2`:** Adding calibration anchors, replacing media, changing intended scoring rules, or retiring underdetermined tasks are tracked in Issues for batched `v0.2` revision so `v0.1` leaderboard scores stay comparable.
- **Batching:** Group same-class mechanical repairs across tasks into **one `task-fix` PR** linked to the Issue (`Fixes #123`). Speculative micro-PRs that alter intended task design will be closed.

---

## 3. Two-Reviewer Pipeline & Batched Releases

1. **Automated CI Gate:** Opening or updating a PR auto-applies `new-task` / `task-fix` / `infra`, runs static validation plus `harbor==0.31.0` `oracle/nop` trials, and updates the sticky Task Overview card. Reviewers are not pinged until CI is green.
2. **Two-Reviewer Sign-Off (`2 / 2` Approvals):** Once CI passes, the queue bot sets `waiting-on-reviewer` and assigns **2 independent domain reviewers** from `.github/reviewers.toml`. After **2 human approvals** on the current head commit, the PR moves to `ready-to-merge` for squash merge into `main`.
3. **Batched Releases:** Merged new tasks stage on `main` for `v0.2+` and ship in versioned releases with full-model leaderboard runs and refreshed `registry.json` snapshots.

---

## 4. Public Attribution & Tiered Co-Authorship

### 4.1 Post-Merge Public Recording

To keep pre-merge review impartial and avoid blocking PRs on author metadata formatting, contributor attribution is recorded **post-merge** across three public repository artifacts:
1. **[`CONTRIBUTORS.md`](CONTRIBUTORS.md) Multi-Track Ledger:** Refreshed post-merge via `python3 scripts/update_contributors.py` from merged Git history and optional `[metadata]` fields (`author_name`, `author_github`, `author_organization`, `author_profile`), organized into **Core Team & Maintainers**, **Domain Reviewers**, **Task Authors (with task IDs & qualifying points)**, and **Auditors / Task Fixers / Infrastructure Contributors (with merged PR links)**.
2. **[`CITATION.cff`](CITATION.cff):** Append-only citation file updated at each official release.
3. **GitHub Release Notes:** Per-track contributor acknowledgments published with each release tag.

### 4.2 Recognition Tiers & Co-Authorship Paths

| Tier | Tracks & Qualification Criteria | Recognition |
| :--- | :--- | :--- |
| **Tier 1: Listed Contributor** | Shipped `task-fix` repairs, infrastructure improvements, or `>= 1` accepted new task included in an official release (`v0.2+`) | Listed in `CONTRIBUTORS.md` under the corresponding track, GitHub Release notes, and `CITATION.cff` |
| **Tier 2: Paper & Release Co-Author** | Meet **any one** of the following paths before the release cutoff:<br>• **Path A (New Tasks):** Accumulate **`>= 5.0` qualifying task points** — **`1.0` point** per independent, non-saturated task passing two-reviewer sign-off and **shipping in an official release**; **`0.25` point** per additional variant from the same raw media, public dataset record, or grading template (**capped at `1.5` points per source**); co-authored tasks split points equally.<br>• **Path B (Domain Review):** Serve as an official `Domain Reviewer` and complete **`>= 12`** rigorous task reviews and failure-mode verifications.<br>• **Path C (Core Infra / Major Audit):** Lead core evaluation infrastructure or benchmark-wide quality upgrades (by core team nomination). | All Tier 1 recognition + **co-authorship** on the VLE technical report / paper and release (ordered by qualifying contribution; contributors may opt for acknowledgments only) |
| **Tier 3: Area Lead & Senior Co-Author** | • **Area Leads** coordinating curation and review for one of the 12 domains;<br>• **Faculty / PIs** supervising multiple accepted tasks from their group and participating in manuscript review (coordinate with project leads in advance) | Senior / priority co-authorship standing and release curation sign-off |

### 4.3 Integrity, Exclusivity & Post-Merge Commitments

1. **Credit Finalized at Release:** Points take effect when a task **ships in an official VLE release**, not merely on PR merge. Tasks removed before release due to broken ground truth, reward-hacking shortcuts, license defects, or integrity violations earn no credit.
2. **Exclusivity:** Submitted tasks (under review or merged) must not appear in or be sold to any other benchmark, public dataset, RL environment, or commercial training/evaluation corpus. Distinct tasks built on public scientific data must disclose related prior work.
3. **Post-Merge Maintenance & Failure Analysis:** Co-author candidates agree to stay reachable through release and paper submission to fix environment/verifier edge cases surfaced during full-scale runs and to inspect frontier-agent failure trajectories on their tasks. Unmaintained tasks from unreachable authors may be excluded from the release.
4. **No Data Vendors & Confidentiality:** Commercial vendor-written tasks, leaking hidden ground truth/solutions outside the task directory, or concealing conflicts of interest disqualifies the submission and withdraws credit.
